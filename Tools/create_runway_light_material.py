"""Unreal editor Python: create original instanced emissive runway lamp material."""
import unreal as u
folder='/Game/Flightline/Materials'
name='M_RunwayLamp'
edit=u.MaterialEditingLibrary
def link(source,output,destination,input_name):
    if not edit.connect_material_expressions(source,output,destination,input_name):
        names=list(edit.get_material_expression_input_names(destination))
        raise RuntimeError(f'Runway material link failed: {source.get_name()}[{output}] -> {destination.get_name()}[{input_name}]; available inputs={names}')

def property_link(source,output,prop):
    if not edit.connect_material_property(source,output,prop):
        raise RuntimeError(f'Runway material property link failed: {source.get_name()}[{output}] -> {prop}')
mat=u.load_asset(folder+'/'+name)
if not mat:mat=u.AssetToolsHelpers.get_asset_tools().create_asset(name,folder,u.Material,u.MaterialFactoryNew())
edit.delete_all_material_expressions(mat)
mat.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
edit.set_material_usage(mat,u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
channels=[]
for index in range(3):
    node=edit.create_material_expression(mat,u.MaterialExpressionPerInstanceCustomData,-600,index*100)
    node.set_editor_property('data_index',index)
    node.set_editor_property('const_default_value',1.0)
    channels.append(node)
rg=edit.create_material_expression(mat,u.MaterialExpressionAppendVector,-400,0)
link(channels[0],'',rg,'A')
link(channels[1],'',rg,'B')
rgb=edit.create_material_expression(mat,u.MaterialExpressionAppendVector,-200,0)
link(rg,'',rgb,'A')
link(channels[2],'',rgb,'B')
interpolator=edit.create_material_expression(mat,u.MaterialExpressionVertexInterpolator,-100,0)
link(rgb,'',interpolator,'')
gain=edit.create_material_expression(mat,u.MaterialExpressionConstant,-200,200)
gain.set_editor_property('r',48.0)
multiply=edit.create_material_expression(mat,u.MaterialExpressionMultiply,0,0)
link(interpolator,'',multiply,'A')
link(gain,'',multiply,'B')
inverse=edit.create_material_expression(mat,u.MaterialExpressionEyeAdaptationInverse,200,0)
link(multiply,'',inverse,str(edit.get_material_expression_input_names(inverse)[0]))
property_link(inverse,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
errors=list(edit.recompile_material(mat))
if errors:raise RuntimeError('Runway lamp compilation failed: '+'; '.join(str(x) for x in errors))
if not u.EditorAssetLibrary.save_loaded_asset(mat,False):raise RuntimeError('Runway lamp save failed')
u.log('Runway graph links checked and active-RHI compilation error array empty. NullRHI does not certify SM6 cooking; packaged render verification still required.')



