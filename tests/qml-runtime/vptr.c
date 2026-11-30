/* vptr: test-only virtual pointer for the isolated sway.
   vptr hold           keep a pointer device on the seat until killed
   vptr X Y [click|right|move] [W H]   absolute move in a W x H layout, then act */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <linux/input-event-codes.h>
#include <wayland-client.h>
#include "vp.h"
static struct zwlr_virtual_pointer_manager_v1 *mgr;
static void reg(void *d, struct wl_registry *r, uint32_t n, const char *i, uint32_t v) {
  if (!strcmp(i, zwlr_virtual_pointer_manager_v1_interface.name))
    mgr = wl_registry_bind(r, n, &zwlr_virtual_pointer_manager_v1_interface, 1);
}
static void unreg(void *d, struct wl_registry *r, uint32_t n) {}
static const struct wl_registry_listener rl = { reg, unreg };
static uint32_t t = 1;
int main(int argc, char **argv) {
  struct wl_display *dpy = wl_display_connect(NULL);
  if (!dpy) { fprintf(stderr, "no display\n"); return 1; }
  wl_registry_add_listener(wl_display_get_registry(dpy), &rl, NULL);
  wl_display_roundtrip(dpy);
  if (!mgr) { fprintf(stderr, "no virtual pointer manager\n"); return 1; }
  struct zwlr_virtual_pointer_v1 *p = zwlr_virtual_pointer_manager_v1_create_virtual_pointer(mgr, NULL);
  wl_display_roundtrip(dpy);
  if (argc > 1 && !strcmp(argv[1], "hold")) { while (wl_display_dispatch(dpy) != -1) ; return 0; }
  if (argc < 3) return 2;
  uint32_t x = atoi(argv[1]), y = atoi(argv[2]);
  uint32_t w = argc > 5 ? atoi(argv[4]) : 4480, h = argc > 5 ? atoi(argv[5]) : 1080;
  const char *act = argc > 3 ? argv[3] : "click";
  zwlr_virtual_pointer_v1_motion_absolute(p, t++, x, y, w, h);
  zwlr_virtual_pointer_v1_frame(p);
  wl_display_roundtrip(dpy); usleep(250000);
  if (strcmp(act, "move")) {
    uint32_t b = !strcmp(act, "right") ? BTN_RIGHT : BTN_LEFT;
    zwlr_virtual_pointer_v1_button(p, t++, b, WL_POINTER_BUTTON_STATE_PRESSED);
    zwlr_virtual_pointer_v1_frame(p); wl_display_roundtrip(dpy); usleep(80000);
    zwlr_virtual_pointer_v1_button(p, t++, b, WL_POINTER_BUTTON_STATE_RELEASED);
    zwlr_virtual_pointer_v1_frame(p); wl_display_roundtrip(dpy);
  }
  usleep(200000);
  zwlr_virtual_pointer_v1_destroy(p); wl_display_roundtrip(dpy);
  return 0;
}
