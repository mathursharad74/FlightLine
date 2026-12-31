import unreal as u
mat=u.load_asset('/Game/Flightline/Materials/M_C172Metal')
if not mat: raise RuntimeError('Traffic material is missing')
mat.set_editor_property('used_with_instanced_static_meshes', True)
u.MaterialEditingLibrary.recompile_material(mat)
u.EditorAssetLibrary.save_loaded_asset(mat, False)
u.log('Saved instanced-static-mesh usage for traffic material')
