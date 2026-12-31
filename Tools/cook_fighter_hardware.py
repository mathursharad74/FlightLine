"""Persist the material-usage flags required by runtime batched cockpit hardware."""
import unreal as u

root = '/Game/Flightline/Materials/'
for name in ('M_C172SoftTouch', 'M_C172ControlPlastic', 'M_C172Metal', 'M_C172Panel'):
    mat = u.load_asset(root + name)
    if not mat:
        raise RuntimeError('Missing cockpit hardware material: ' + name)
    u.MaterialEditingLibrary.set_material_usage(mat, u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    if not mat.get_editor_property('used_with_instanced_static_meshes'):
        raise RuntimeError('Could not set InstancedStaticMeshes on ' + name)
    if not u.EditorAssetLibrary.save_loaded_asset(mat, False):
        raise RuntimeError('Could not save ' + name)
    u.log('Fighter hardware shader usage verified and saved: ' + name)
