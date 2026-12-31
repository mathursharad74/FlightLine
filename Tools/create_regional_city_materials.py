"""Original city facade shaders and closed canonical roof meshes; no copied facade photographs."""
import unreal as u
from pathlib import Path
R=Path(__file__).resolve().parents[1];D=R/'SourceAssets/RegionalCities/Models';D.mkdir(parents=True,exist_ok=True)
E=u.MaterialEditingLibrary
for kind in ['Brick','Stone','Glass','Roof']:
 folder='/Game/Flightline/Materials';name='M_City'+kind;m=u.load_asset(folder+'/'+name) or u.AssetToolsHelpers.get_asset_tools().create_asset(name,folder,u.Material,u.MaterialFactoryNew());E.delete_all_material_expressions(m);m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_DEFAULT_LIT);m.set_editor_property('blend_mode',u.BlendMode.BLEND_MASKED)
 def n(cls):return E.create_material_expression(m,cls)
 def link(a,p,b,q):assert E.connect_material_expressions(a,p,b,q),(str(type(a)),p,str(type(b)),q)
 def mask(a,channel):
  v=n(u.MaterialExpressionComponentMask)
  for key in ['r','g','b','a']:v.set_editor_property(key,key==channel)
  link(a,'',v,'');return v
 def scalar(v):x=n(u.MaterialExpressionConstant);x.set_editor_property('r',v);return x
 def mul(a,b):x=n(u.MaterialExpressionMultiply);link(a,'',x,'A');link(b,'',x,'B');return x
 if kind=='Roof':
  base=n(u.MaterialExpressionConstant3Vector);base.set_editor_property('constant',u.LinearColor(.065,.073,.078,1))
 else:
  tex=u.load_asset(folder+'/T_Facade_'+kind);assert tex
  pos=n(u.MaterialExpressionWorldPosition);normal=n(u.MaterialExpressionPixelNormalWS);horizontal=n(u.MaterialExpressionAdd);a=mul(mask(pos,'r'),mul(mask(normal,'g'),scalar(-1)));b=mul(mask(pos,'g'),mask(normal,'r'));link(a,'',horizontal,'A');link(b,'',horizontal,'B');uv=n(u.MaterialExpressionAppendVector);link(mul(horizontal,scalar(1/600)),'',uv,'A');link(mul(mask(pos,'b'),scalar(1/400)),'',uv,'B');base=n(u.MaterialExpressionTextureSample);base.set_editor_property('texture',tex);base.set_editor_property('sampler_type',u.MaterialSamplerType.SAMPLERTYPE_COLOR);link(uv,'',base,'')
 custom=[]
 for k in range(3):
  c=n(u.MaterialExpressionPerInstanceCustomData);c.set_editor_property('data_index',k);c.set_editor_property('const_default_value',1);custom.append(c)
 rg=n(u.MaterialExpressionAppendVector);link(custom[0],'',rg,'A');link(custom[1],'',rg,'B');rgb=n(u.MaterialExpressionAppendVector);link(rg,'',rgb,'A');link(custom[2],'',rgb,'B');v=n(u.MaterialExpressionVertexInterpolator);link(rgb,'',v,'');color=n(u.MaterialExpressionVertexColor);base=mul(mul(mul(base,v),color),scalar(3));assert E.connect_material_property(base,'',u.MaterialProperty.MP_BASE_COLOR)
 visible=n(u.MaterialExpressionScalarParameter);visible.set_editor_property('parameter_name','CityVisible');visible.set_editor_property('default_value',1);assert E.connect_material_property(visible,'',u.MaterialProperty.MP_OPACITY_MASK)
 for prop,value in [(u.MaterialProperty.MP_ROUGHNESS,.95 if kind!='Glass' else .68),(u.MaterialProperty.MP_SPECULAR,.08)]:assert E.connect_material_property(scalar(value),'',prop)
 E.set_material_usage(m,u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES);errors=list(E.recompile_material(m));assert not errors,errors;assert u.EditorAssetLibrary.save_loaded_asset(m,False)
for name,ridge in [('Gable',50),('Hip',25)]:
 points=[(-50,-50,0),(50,-50,0),(50,50,0),(-50,50,0),(-ridge,0,100),(ridge,0,100)];faces=[(0,1,5),(0,5,4),(3,4,5),(3,5,2),(0,4,3),(1,2,5),(0,3,2),(0,2,1)];p=D/('SM_City'+name+'.obj');p.write_text('\n'.join(['o SM_City'+name]+['v %s %s %s'%v for v in points]+['f %d %d %d'%tuple(i+1 for i in f) for f in faces])+'\n',encoding='utf-8')
 task=u.AssetImportTask();task.set_editor_property('filename',str(p));task.set_editor_property('destination_path','/Game/Flightline/Geometry');task.set_editor_property('destination_name','SM_City'+name);task.set_editor_property('automated',True);task.set_editor_property('replace_existing',True);task.set_editor_property('save',True);options=u.FbxImportUI();options.set_editor_property('import_mesh',True);options.set_editor_property('import_materials',False);options.set_editor_property('import_textures',False);options.set_editor_property('automated_import_should_detect_type',False);options.set_editor_property('mesh_type_to_import',u.FBXImportType.FBXIT_STATIC_MESH);data=options.get_editor_property('static_mesh_import_data');data.set_editor_property('combine_meshes',True);data.set_editor_property('auto_generate_collision',False);task.set_editor_property('options',options);u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task]);mesh=u.load_asset('/Game/Flightline/Geometry/SM_City'+name);assert mesh;mesh.set_material(0,u.load_asset('/Game/Flightline/Materials/M_CityRoof'));assert u.EditorAssetLibrary.save_loaded_asset(mesh,False)
u.log('REGIONAL_CITY_ART_READY: four matte warm-publication shaders, closed original gable/hip roofs')
