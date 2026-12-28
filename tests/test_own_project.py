"""Native own-project image rejection and state regression, no provider contact."""
import pathlib
import sys
import tempfile
import bpy

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import blender_buddy as bb

bpy.ops.wm.read_factory_settings(use_empty=False)
bb.register()
assert not bpy.app.online_access
ctx = bpy.context
assert bpy.ops.buddy.own_project_start() == {'FINISHED'}
scene = ctx.scene

def state():
    return (scene.buddy_project_reference, tuple(ctx.selected_objects),
            ctx.view_layer.objects.active, set(bpy.data.images), set(bpy.data.objects))

def refusal(path):
    try:
        return bpy.ops.buddy.project_reference(filepath=str(path)) == {'CANCELLED'}
    except RuntimeError as error:
        return 'Could not add the reference' in str(error)

with tempfile.TemporaryDirectory() as directory:
    root = pathlib.Path(directory)
    path = root / 'reference.png'
    image = bpy.data.images.new('Native source fixture', width=32, height=16)
    image.filepath_raw = str(path)
    image.file_format = 'PNG'
    image.save()
    bpy.data.images.remove(image)
    assert bpy.ops.buddy.project_reference(filepath=str(path)) == {'FINISHED'}
    reference = scene.buddy_project_reference
    assert reference.type == 'EMPTY' and reference.data.source == 'FILE'
    assert reference.data.packed_file and reference.data.packed_file.size > 0
    assert reference.data.size[:] == (32, 16) and reference.data.has_data
    for name, content in [('plain.txt', b'not an image'), ('corrupt.png', b'not an image'),
                          ('empty.png', b''), ('truncated.png', path.read_bytes()[:30])]:
        invalid = root / name
        invalid.write_bytes(content)
        before = state()
        assert refusal(invalid), name
        assert state() == before, name
    path.unlink()
    reference.data.reload()
    assert reference.data.size[:] == (32, 16) and reference.data.has_data
    assert reference.data.packed_file and reference.data.packed_file.size > 0
print('OWN_PROJECT_REFERENCE_PASS native real decode, four hostile inputs, no scene mutation, packed cold source')
