"""Import original beach diffuse detail and rebuild the shared terrain graph."""
from pathlib import Path
import unreal as u,runpy
R=Path(__file__).resolve().parents[1];S=R/'SourceAssets/CoastalSurfaces';E=u.MaterialEditingLibrary;folder='/Game/Flightline/Materials'
for src,name in [('CoastalDetail.png','T_CoastalDetail'),('CoastalMaskBlack.png','T_CoastalMaskBlack')]:
 t=u.AssetImportTask();t.set_editor_property('filename',str(S/src));t.set_editor_property('destination_path','/Game/Flightline/Textures');t.set_editor_property('destination_name',name);t.set_editor_property('automated',True);t.set_editor_property('replace_existing',True);t.set_editor_property('save',True);u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t]);tex=u.load_asset('/Game/Flightline/Textures/'+name);assert tex;tex.set_editor_property('srgb',False);tex.set_editor_property('filter',u.TextureFilter.TF_TRILINEAR);tex.set_editor_property('mip_gen_settings',u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE);assert u.EditorAssetLibrary.save_loaded_asset(tex,False)
runpy.run_path(str(R/'Tools/create_regional_terrain_material.py'),run_name='__main__');u.log('COASTAL_MATERIALS_SAVED')
