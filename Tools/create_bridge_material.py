import unreal as u
E=u.MaterialEditingLibrary
folder='/Game/Flightline/Materials';m=u.load_asset(folder+'/M_BridgeStructure') or u.AssetToolsHelpers.get_asset_tools().create_asset('M_BridgeStructure',folder,u.Material,u.MaterialFactoryNew())
E.delete_all_material_expressions(m);m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_DEFAULT_LIT)
v=E.create_material_expression(m,u.MaterialExpressionVertexColor);assert E.connect_material_property(v,'',u.MaterialProperty.MP_BASE_COLOR)
for prop,value in [(u.MaterialProperty.MP_ROUGHNESS,.95),(u.MaterialProperty.MP_SPECULAR,.05)]:
 n=E.create_material_expression(m,u.MaterialExpressionConstant);n.set_editor_property('r',value);assert E.connect_material_property(n,'',prop)
m.set_editor_property('blend_mode',u.BlendMode.BLEND_MASKED)
visible=E.create_material_expression(m,u.MaterialExpressionScalarParameter);visible.set_editor_property('parameter_name','RoadVisible');visible.set_editor_property('default_value',1);assert E.connect_material_property(visible,'',u.MaterialProperty.MP_OPACITY_MASK)
E.set_material_usage(m,u.MaterialUsage.MATUSAGE_NANITE);E.recompile_material(m);assert u.EditorAssetLibrary.save_loaded_asset(m,False)
u.log('BRIDGE_STRUCTURE_MATERIAL_SAVED')
