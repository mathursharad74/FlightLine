from pathlib import Path
import unreal as u
m=u.load_asset('/Game/Flightline/Materials/M_C172Window')
e=u.MaterialEditingLibrary
e.delete_all_material_expressions(m)
m.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
m.set_editor_property('two_sided',True)
m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_DEFAULT_LIT)
def node(kind):return e.create_material_expression(m,kind,0,0)
color=node(u.MaterialExpressionConstant3Vector);color.set_editor_property('constant',u.LinearColor(.8,.9,1,1));e.connect_material_property(color,'',u.MaterialProperty.MP_BASE_COLOR)
for prop,value in [(u.MaterialProperty.MP_ROUGHNESS,.12),(u.MaterialProperty.MP_SPECULAR,.1)]:
    n=node(u.MaterialExpressionConstant);n.set_editor_property('r',value);e.connect_material_property(n,'',prop)
f=node(u.MaterialExpressionFresnel)
a=node(u.MaterialExpressionMultiply);a.set_editor_property('const_b',.025);e.connect_material_expressions(f,'',a,'A')
b=node(u.MaterialExpressionAdd);b.set_editor_property('const_b',.002);e.connect_material_expressions(a,'',b,'A');e.connect_material_property(b,'',u.MaterialProperty.MP_OPACITY)
e.recompile_material(m);u.EditorAssetLibrary.save_loaded_asset(m,False)
u.log('Clear restrained cockpit window glass saved')
