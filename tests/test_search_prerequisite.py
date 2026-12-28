"""Native draw and explicit Edit Mode transition, for both search surfaces."""
import pathlib
import sys
import types
import bpy

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import blender_buddy as bb

bb.register()
ctx = bpy.context
wm = ctx.window_manager
assert bpy.app.background and not bpy.app.online_access

class Layout:
    def __init__(self, events): self.events = events
    def box(self): return Layout(self.events)
    row = column = lambda self, **kw: Layout(self.events)
    def prop(self, *args, **kwargs): pass
    def separator(self, **kwargs): pass
    def label(self, text="", **kwargs): self.events.append(("label", text))
    def operator(self, name, text="", **kwargs):
        op = types.SimpleNamespace()
        self.events.append(("operator", name, op))
        return op

checks = []
def check(label, condition):
    assert condition, label
    checks.append(label)
    print("PREREQUISITE_PASS", label, flush=True)

def draw(own):
    ctx.scene.buddy_own_project = own
    events = []
    if own:
        bb._draw_own_project(Layout(events), ctx)
    else:
        bb._draw_search(Layout(events), ctx)
    labels = " ".join(e[1] for e in events if e[0] == "label")
    actions = [e[2].action_id for e in events
               if e[0] == "operator" and e[1] == "buddy.action"]
    return labels, actions

def available():
    return [a["id"] for a in bb.search_actions(wm.buddy_query,
                 available_only=True, context=ctx)[:10]]

wm.buddy_query = "Loop Cut"
assert bb.search_actions(wm.buddy_query)[0]["id"] == "loop_cut"
cube = ctx.object
assert cube and cube.type == "MESH" and cube.select_get()
before = (ctx.mode, tuple(ctx.selected_objects), ctx.object,
          len(cube.data.vertices), len(cube.data.polygons), wm.buddy_query)
for own in (False, True):
    labels, actions = draw(own)
    check(f"{own} explicit edit prerequisite", "Loop Cut needs Edit Mode." in labels)
    check(f"{own} only existing mode button before ordinary matches",
          actions == ["start_shaping"] + available() and "loop_cut" not in actions)
    check(f"{own} draw has no scene or query side effect",
          before == (ctx.mode, tuple(ctx.selected_objects), ctx.object,
                     len(cube.data.vertices), len(cube.data.polygons), wm.buddy_query))

check("explicit existing button enters edit mode", bpy.ops.buddy.action(action_id="start_shaping") == {"FINISHED"}
      and ctx.mode == "EDIT_MESH" and wm.buddy_query == "Loop Cut")
for own in (False, True):
    labels, actions = draw(own)
    check(f"{own} original query reveals actual target after mode change",
          "Loop Cut needs Edit Mode." not in labels and actions == available()
          and "loop_cut" in actions)
assert bpy.ops.object.mode_set(mode="OBJECT") == {"FINISHED"}

# Other precise Edit Mode actions get the same shared explanation.
wm.buddy_query = "Bevel"
assert bb.search_actions(wm.buddy_query)[0]["id"] == "round_edge"
for own in (False, True):
    labels, actions = draw(own)
    check(f"{own} Bevel prerequisite", "Bevel needs Edit Mode." in labels
          and actions == ["start_shaping"] + available() and "round_edge" not in actions)

# Ordinary available matches and gibberish retain the original search behavior.
for query in ("add a box", "xyzqq zzz blorp"):
    wm.buddy_query = query
    for own in (False, True):
        labels, actions = draw(own)
        check(f"{own} preserve ordinary {query}", actions == available()
              and "needs Edit Mode." not in labels)

# No object, or a selected nonmesh, cannot be offered the prerequisite button.
wm.buddy_query = "Loop Cut"
for ob in tuple(ctx.selected_objects): ob.select_set(False)
ctx.view_layer.objects.active = None
for own in (False, True):
    labels, actions = draw(own)
    check(f"{own} nothing selected", "Loop Cut needs Edit Mode." in labels
          and "Pick an editable mesh first" in labels and actions == available()
          and "start_shaping" not in actions)
# Blender can retain an active but deselected mesh. That is not picked.
ctx.view_layer.objects.active = cube
assert ctx.object == cube and not cube.select_get()
for own in (False, True):
    labels, actions = draw(own)
    check(f"{own} active but unselected mesh", "Pick an editable mesh first" in labels
          and actions == available() and "start_shaping" not in actions)
cube.select_set(True)
assert bpy.ops.object.mode_set(mode="SCULPT") == {"FINISHED"}
for own in (False, True):
    labels, actions = draw(own)
    check(f"{own} other mode no prerequisite dispatch",
          "Return to Object Mode, then enter Edit Mode." in labels
          and actions == available() and ctx.mode == "SCULPT")
assert bpy.ops.object.mode_set(mode="OBJECT") == {"FINISHED"}
bpy.ops.object.camera_add()
for own in (False, True):
    labels, actions = draw(own)
    check(f"{own} camera selected", "Loop Cut needs Edit Mode." in labels
          and "Pick an editable mesh first" in labels and actions == available()
          and "start_shaping" not in actions)
check("negative cases remain in original query and mode",
      ctx.mode == "OBJECT" and ctx.object.type == "CAMERA" and wm.buddy_query == "Loop Cut")
bb.unregister()
print("SEARCH_PREREQUISITE_TOTAL",len(checks),flush=True)
