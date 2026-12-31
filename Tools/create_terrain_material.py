"""Create lit orthophoto terrain and an explicitly approximate mean-sea surface."""
import unreal as u
tools=u.AssetToolsHelpers.get_asset_tools();edit=u.MaterialEditingLibrary;folder='/Game/Flightline/Materials'
def get(name):
    mat=u.load_asset(folder+'/'+name) or tools.create_asset(name,folder,u.Material,u.MaterialFactoryNew())
    edit.delete_all_material_expressions(mat);mat.set_editor_property('two_sided',False)
    mat.set_editor_property('used_with_instanced_static_meshes',True)
    return mat
def constant(mat,value,x,y):
    n=edit.create_material_expression(mat,u.MaterialExpressionConstant,x,y);n.set_editor_property('r',value);return n
terrain=get('M_MATerrain')
sample=edit.create_material_expression(terrain,u.MaterialExpressionTextureSampleParameter2D,-500,0)
sample.set_editor_property('parameter_name','BaseTexture')
sample.set_editor_property('texture',u.load_asset('/Engine/EngineResources/WhiteSquareTexture'))
edit.connect_material_property(sample,'RGB',u.MaterialProperty.MP_BASE_COLOR)
wet=edit.create_material_expression(terrain,u.MaterialExpressionScalarParameter,-650,240);wet.set_editor_property('parameter_name','WeatherWetness');wet.set_editor_property('default_value',0)
rough=edit.create_material_expression(terrain,u.MaterialExpressionLinearInterpolate,-250,240)
edit.connect_material_expressions(constant(terrain,.95,-500,280),'',rough,'A');edit.connect_material_expressions(constant(terrain,.48,-500,380),'',rough,'B');edit.connect_material_expressions(wet,'',rough,'Alpha');edit.connect_material_property(rough,'',u.MaterialProperty.MP_ROUGHNESS)
edit.recompile_material(terrain);u.EditorAssetLibrary.save_loaded_asset(terrain,False)
# Stable ocean and facade palette share one maintained material factory.
from pathlib import Path
exec((Path(u.Paths.project_dir())/'Tools/create_city_water_materials.py').read_text(encoding='utf-8-sig'))
print('Measured terrain material ready; sea plane is visual NAVD88-zero approximation, not tide or wave simulation.')
