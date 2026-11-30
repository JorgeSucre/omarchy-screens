"""Static checks on the panel's commands."""

import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

from display_fixtures import (
    PANEL_BETA_DESC, PANEL_BETA_MODES, HERE, LUA, PANEL_ALPHA_DESC, PANEL_ALPHA_MODES, USER_MONITORS_LUA, Sandbox,
    live_panel_beta, live_panel_alpha, want_panel_beta, want_panel_alpha,
)
from test_workspaces import load_ctl


class NightLight(unittest.TestCase):
    def test_off_restores_identity_like_omarchy(self):
        with open(os.path.join(os.path.dirname(HERE), "Screens.qml"), encoding="utf-8") as fh:
            qml = fh.read()
        body = qml[qml.index("function setNightlight(value)"):qml.index("function previewNightlight", qml.index("function setNightlight(value)"))]
        self.assertIn('setNightlightProc.command = [root.nightlightCtl, "set", String(temp)]', body)
        self.assertNotIn("root.nightlightTemp = temp", body)
        self.assertIn("Night Light change failed; checking the active setting.", qml)
        self.assertIn("root.confirmedNightlightTemp = Model.clampNightlight(t)", qml)
        self.assertIn("root.nightlightTemp = root.confirmedNightlightTemp", qml)
        process = qml[qml.index("id: setNightlightProc"):qml.index("id: nightlightDebounce")]
        self.assertIn("nightlightProbeProc.running = true", process)
        self.assertNotIn("pkill", qml)

    def test_brightness_wrapper_is_not_distributed(self):
        self.assertFalse(os.path.exists(os.path.join(HERE, "..", "scripts", "omarchy-brightness-display")))
        self.assertIn('"omarchy-brightness-display", "--monitor", name', read("Screens.qml"))


ROOT = os.path.dirname(HERE)


def read(name):
    with open(os.path.join(ROOT, name), encoding="utf-8") as fh:
        return fh.read()


class DisplayIntegration(unittest.TestCase):
    """Screens stands in for Omarchy's Display through the shell's clone mechanism."""

    def test_manifest_declares_display_as_its_source(self):
        manifest = json.loads(read("manifest.json"))
        self.assertEqual(manifest["omarchy"]["clonedFrom"], "omarchy.monitor")
        self.assertEqual(manifest["barWidget"]["displayName"], "Display")
        self.assertIn("bar-widget", manifest["kinds"])

    def test_answers_displays_ipc_contract(self):
        qml = read("Screens.qml")
        start = qml.index('target: "omarchy.monitor"')
        block = qml[start:qml.index("}\n\n", qml.index("function toggle", start))]
        for fn in ("function brightness(percent: string): string", "function state(): string",
                   "function open()", "function close()", "function show()", "function hide()",
                   "function toggle()"):
            self.assertIn(fn, block)
        self.assertIn("enabled: root.isFocusedBar", qml[qml.rindex("IpcHandler {", 0, start):start])

    def test_bar_button_looks_and_scrolls_like_display(self):
        qml = read("Screens.qml")
        self.assertIn('text: Quickshell.screens.length > 1 ? "󰍺" : "󰍹"', qml)
        self.assertIn("onWheelMoved", qml)
        self.assertIn('summon("omarchy.osd"', qml)


class ApplyFooter(unittest.TestCase):
    def test_refusal_and_consent_are_shown_next_to_apply(self):
        qml = read("Screens.qml")
        dock = qml[qml.index("id: applyDock"):]
        self.assertIn("root.safetyError", dock[:dock.index("Row {")])
        self.assertIn('text: "Allow and apply"', dock)
        self.assertIn("visible: root.layoutDirty || root.pendingConfirm || !!root.safetyError", dock)

    def test_apply_requires_a_real_valid_draft(self):
        qml = read("Screens.qml")
        self.assertIn("Model.sameLayout(root.liveMonitors, root.monitors)", qml)
        self.assertIn("Model.validLayout(root.monitors)", qml)
        self.assertIn("if (preview && !root.canApply) return", qml)
        self.assertIn("active: root.canApply", qml)

    def test_draft_lifecycle_uses_confirmed_preview_and_reconciliation_states(self):
        qml = read("Screens.qml")
        adopt = qml[qml.index("function adopt(data)"):qml.index("function mutateSelected", qml.index("function adopt(data)"))]
        self.assertIn("root.mergeIncomingLayout(list)", adopt)
        self.assertIn("Model.reconcileDraft(root.liveMonitors, root.monitors, list || [])", qml)
        self.assertIn('root.layoutTransaction === "external-finish"', adopt)
        self.assertIn("root.acceptLayoutState(list)", adopt)
        self.assertIn("root.previewMonitors = Model.clone(root.monitors)", qml)
        self.assertIn('root.layoutTransaction = "keeping"', qml)
        self.assertIn('root.layoutTransaction = "reverting"', qml)
        self.assertIn("Model.confirmedDraft(list || [])", qml)
        self.assertIn("Model.discardedDraft(root.liveMonitors)", qml)
        self.assertIn("onMonitorsChanged: root.suppressFormChanges()", qml)
        self.assertIn("root.suppressFormChanges()", qml[qml.index("onSelectedIndexChanged:"):])
        self.assertIn("if (!root.selected || root.syncingForm) return", qml)


class LazyPanel(unittest.TestCase):
    def test_panel_body_is_built_on_first_open(self):
        qml = read("Screens.qml")
        self.assertIn("active: built || panel.open", qml)
        self.assertIn("sourceComponent: panelBody", qml)


class InternalRecovery(unittest.TestCase):
    def test_monitor_event_bursts_are_debounced_and_single_flight(self):
        service = read("Service.qml")
        self.assertIn("property bool recoverAgain: false", service)
        self.assertIn("if (recoverProc.running)", service)
        self.assertIn("recoverDebounce.restart()", service)
        timer = service[service.index("id: recoverDebounce"):service.index("FileView {", service.index("id: recoverDebounce"))]
        self.assertIn("interval: 300", timer)
        self.assertIn("repeat: false", timer)
        self.assertNotIn("recoverRetry", service)


class RuntimeFoundRegressions(unittest.TestCase):
    """Found by driving the panel in an isolated Quickshell (tests/qml-runtime)."""

    def block(self, qml, marker):
        start = qml.index(marker)
        depth, i = 0, qml.rindex("{", 0, start)
        for j in range(i, len(qml)):
            depth += {"{": 1, "}": -1}.get(qml[j], 0)
            if depth == 0:
                return qml[i:j + 1]
        raise AssertionError("unbalanced block at " + marker)

    def test_every_process_started_with_applying_clears_it(self):
        qml = read("Screens.qml")
        for proc in ("keepProc", "revertProc", "applyProc"):
            with self.subTest(proc=proc):
                body = self.block(qml, "id: %s\n" % proc)
                self.assertIn("onExited", body)
                self.assertIn("root.applying = false", body)

    def test_night_light_error_is_laid_out_with_its_section(self):
        qml = read("Screens.qml")
        header = self.block(qml, "id: profileLabel")
        self.assertNotIn("nightlightError", header)
        section = self.block(qml, "id: nightlightSlider")
        after = qml[qml.index(section) + len(section):]
        self.assertLess(after.index("text: root.nightlightError"), after.index("Column {"))


if __name__ == "__main__":
    unittest.main()


if __name__ == "__main__":
    unittest.main()
