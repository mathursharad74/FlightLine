"""Run in Unreal Editor Python after import_assets.py. Saves the real Logan map."""
import json, hashlib
from pathlib import Path
import unreal as u

ROOT=Path(u.Paths.project_dir()).resolve()
BASE='/Game/Flightline'
ASSETS=u.AssetToolsHelpers.get_asset_tools()
MEL=u.MaterialEditingLibrary

def material(name,color=(.5,.5,.5),roughness=.8,texture=None,normal=None,roughtex=None):
    path=BASE+'/Materials/M_'+name
    if u.EditorAssetLibrary.does_asset_exist(path):
        mat=u.load_asset(path)
        if name in ['Glass','Brick','Stone','Roof']:
            MEL.set_material_usage(mat,u.MaterialUsage.MATUSAGE_NANITE)
            MEL.recompile_material(mat);u.EditorAssetLibrary.save_loaded_asset(mat,False)
        return mat
    mat=ASSETS.create_asset('M_'+name,BASE+'/Materials',u.Material,u.MaterialFactoryNew())
    mat.set_editor_property('two_sided',True)
    c=MEL.create_material_expression(mat,u.MaterialExpressionConstant3Vector,-400,0)
    c.set_editor_property('constant',u.LinearColor(*color,1));MEL.connect_material_property(c,'',u.MaterialProperty.MP_BASE_COLOR)
    r=MEL.create_material_expression(mat,u.MaterialExpressionConstant,-400,200)
    r.set_editor_property('r',roughness);MEL.connect_material_property(r,'',u.MaterialProperty.MP_ROUGHNESS)
    for tex,prop,sampler in [(texture,u.MaterialProperty.MP_BASE_COLOR,u.MaterialSamplerType.SAMPLERTYPE_COLOR),(normal,u.MaterialProperty.MP_NORMAL,u.MaterialSamplerType.SAMPLERTYPE_NORMAL),(roughtex,u.MaterialProperty.MP_ROUGHNESS,u.MaterialSamplerType.SAMPLERTYPE_MASKS)]:
        if not tex:continue
        asset=u.load_asset(tex)
        if not asset:raise RuntimeError('Missing required texture '+tex)
        expr=MEL.create_material_expression(mat,u.MaterialExpressionTextureSample,-700,0)
        expr.set_editor_property('texture',asset);expr.set_editor_property('sampler_type',sampler)
        MEL.connect_material_property(expr,'RGB' if prop!=u.MaterialProperty.MP_ROUGHNESS else 'R',prop)
    if name in ['Glass','Brick','Stone','Roof']:MEL.set_material_usage(mat,u.MaterialUsage.MATUSAGE_NANITE)
    MEL.recompile_material(mat);u.EditorAssetLibrary.save_loaded_asset(mat,False)
    return mat

def main():
    manifest=json.loads((ROOT/'SourceAssets/DerivedGeometry/geometry-manifest.json').read_text())
    source=ROOT/'SourceAssets/DerivedGeometry'
    for row in manifest['meshes']:
        if hashlib.sha256((source/row['file']).read_bytes()).hexdigest()!=row['sha256']:raise RuntimeError('Geometry hash mismatch')
    u.EditorAssetLibrary.make_directory(BASE+'/Materials')
    for kind in ['Glass','Brick','Stone']:
        if u.EditorAssetLibrary.does_asset_exist(BASE+'/Materials/T_Facade_'+kind):continue
        task=u.AssetImportTask();task.set_editor_property('filename',str(source/('Facade_'+kind+'.png')))
        task.set_editor_property('destination_path',BASE+'/Materials');task.set_editor_property('destination_name','T_Facade_'+kind)
        task.set_editor_property('automated',True);task.set_editor_property('save',True);ASSETS.import_asset_tasks([task])
    materials={k:material(k,c,r,texture=BASE+'/Materials/T_Facade_'+k) for k,c,r in [('Glass',(.12,.18,.23),.32),('Brick',(.39,.22,.16),.85),('Stone',(.53,.51,.46),.9)]}
    materials['Roof']=material('Roof',texture=BASE+'/Pbr/T_bicolour_gravel_color',normal=BASE+'/Pbr/T_bicolour_gravel_normal',roughtex=BASE+'/Pbr/T_bicolour_gravel_roughness')
    materials['White']=material('White',(.86,.88,.85),.85)
    materials['Metal']=material('Metal',(.42,.47,.49),.45)
    materials['Blue']=material('Blue',(.04,.16,.29),.4)
    materials['Dark']=material('Dark',(.04,.05,.055),.65)
    materials['Asphalt']=material('Asphalt',texture=BASE+'/Pbr/T_asphalt_02_color',normal=BASE+'/Pbr/T_asphalt_02_normal',roughtex=BASE+'/Pbr/T_asphalt_02_roughness')
    for row in manifest['meshes']:
        k=row['material']
        if k.startswith('Aerial:') and k not in materials:materials[k]=material(k.replace(':','_'),texture=BASE+'/Aerial/T_'+k.split(':')[1])
    tasks=[]
    for row in manifest['meshes']:
        destination=BASE+'/Geometry/'+row['name']
        # Reimport corrected city footprints and roof props; other meshes are unchanged.
        if u.EditorAssetLibrary.does_asset_exist(destination) and not row['name'].startswith(('City_','AirportProps_')):continue
        options=u.FbxImportUI()
        options.set_editor_property('import_mesh',True);options.set_editor_property('import_materials',False);options.set_editor_property('import_textures',False)
        options.set_editor_property('import_as_skeletal',False)
        options.set_editor_property('automated_import_should_detect_type',False)
        options.set_editor_property('mesh_type_to_import',u.FBXImportType.FBXIT_STATIC_MESH)
        data=options.get_editor_property('static_mesh_import_data')
        data.set_editor_property('combine_meshes',True);data.set_editor_property('auto_generate_collision',False)
        data.set_editor_property('generate_lightmap_u_vs',False)
        data.set_editor_property('import_uniform_scale',1.0)
        data.set_editor_property('convert_scene',False);data.set_editor_property('convert_scene_unit',False)
        task=u.AssetImportTask();task.set_editor_property('filename',str(source/row['file']))
        task.set_editor_property('destination_path',BASE+'/Geometry');task.set_editor_property('destination_name',row['name'])
        task.set_editor_property('automated',True);task.set_editor_property('save',True);task.set_editor_property('options',options)
        task.set_editor_property('replace_existing',True)
        task.set_editor_property('factory',u.FbxFactory())
        tasks.append(task)
    # Batches avoid excessive importer peak memory.
    for start in range(0,len(tasks),24):ASSETS.import_asset_tasks(tasks[start:start+24])
    levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
    map_path=BASE+'/Maps/Logan'
    if u.EditorAssetLibrary.does_asset_exist(map_path):levels.load_level(map_path)
    elif not levels.new_level(map_path):raise RuntimeError('Could not create Logan')
    actors=u.get_editor_subsystem(u.EditorActorSubsystem)
    for actor in actors.get_all_level_actors():
        if str(actor.get_actor_label()).startswith('FL_'):actors.destroy_actor(actor)
    spawned=[]
    for row in manifest['meshes']:
        mesh=u.load_asset(BASE+'/Geometry/'+row['name'])
        if not isinstance(mesh,u.StaticMesh):raise RuntimeError('No imported mesh '+row['name'])
        mesh.set_material(0,materials[row['material']])
        if row['name'].startswith('City_'):
            subsystem=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
            build=subsystem.get_lod_build_settings(mesh,0) if subsystem else None
            if build and not build.get_editor_property('use_full_precision_u_vs'):
                build.set_editor_property('use_full_precision_u_vs',True)
                subsystem.set_lod_build_settings(mesh,0,build)
        if row['name'].startswith('City_'):
            nanite=mesh.get_editor_property('nanite_settings')
            if not nanite.get_editor_property('enabled'):
                nanite.set_editor_property('enabled',True);mesh.set_editor_property('nanite_settings',nanite)
        u.EditorAssetLibrary.save_loaded_asset(mesh,False)
        a=actors.spawn_actor_from_class(u.StaticMeshActor,u.Vector(0,0,0))
        if not a:raise RuntimeError('Could not spawn StaticMeshActor in editor world')
        a.static_mesh_component.set_static_mesh(mesh);a.set_actor_label('FL_'+row['name'])
        comp=a.static_mesh_component;comp.set_editor_property('mobility',u.ComponentMobility.STATIC)
        comp.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
        spawned.append(a)
    sun=actors.spawn_actor_from_class(u.DirectionalLight,u.Vector(0,0,100000),u.Rotator(-35,-45,0));sun.set_actor_label('FL_Sun')
    sun.light_component.set_editor_property('mobility',u.ComponentMobility.MOVABLE)
    sun.light_component.set_intensity(60000)
    sun.light_component.set_editor_property('atmosphere_sun_light',True)
    atmosphere=actors.spawn_actor_from_class(u.SkyAtmosphere,u.Vector(0,0,-100));atmosphere.set_actor_label('FL_Atmosphere')
    sky=actors.spawn_actor_from_class(u.SkyLight,u.Vector(0,0,50000));sky.set_actor_label('FL_HDRSkyLight')
    sc=sky.light_component;sc.set_editor_property('mobility',u.ComponentMobility.MOVABLE)
    sc.set_editor_property('source_type',u.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP)
    hdr=u.load_asset(BASE+'/Sky/T_kloppenheim_06_puresky_2k')
    if not isinstance(hdr,u.TextureCube):raise RuntimeError('HDR sky was not imported as TextureCube')
    sc.set_cubemap(hdr);sc.set_intensity(1)
    # Fixed exposure keeps aerial textures and black instrument faces legible.
    post=actors.spawn_actor_from_class(u.PostProcessVolume,u.Vector(0,0,0));post.set_actor_label('FL_Exposure')
    post.set_editor_property('unbound',True)
    settings=post.get_editor_property('settings')
    settings.set_editor_property('override_auto_exposure_min_brightness',True);settings.set_editor_property('override_auto_exposure_max_brightness',True)
    settings.set_editor_property('auto_exposure_min_brightness',12.0);settings.set_editor_property('auto_exposure_max_brightness',12.0)
    settings.set_editor_property('override_auto_exposure_bias',True);settings.set_editor_property('auto_exposure_bias',0.0)
    post.set_editor_property('settings',settings)
    # UE5.8 camera setter requires a viewport key and has no viewport in commandlets.
    if not levels.save_current_level():raise RuntimeError('Cannot save scene')
    report=dict(map=map_path,static_mesh_actors=len(spawned),building_parts=manifest['building_parts'],aerial_tiles=61,runways=6,rooftop_hvac=manifest.get('rooftop_hvac'),approximate_parked_aircraft=manifest.get('approximate_parked_aircraft'),triangles=manifest['total_triangles'],source_sha256=manifest['source_sha256'],hdr_lighting=True,flat_ground=True,facade_materials='procedural facade approximations')
    report['lighting']={'sun_lux':60000,'fixed_ev100':12,'exposure_bias':0,'hdr_skylight_intensity':1,'nanite_material_usage':True}
    sample=u.load_asset(BASE+'/Geometry/Runway_0').get_bounds()
    report['runway_0_bounds']={'origin':[sample.origin.x,sample.origin.y,sample.origin.z],'extent':[sample.box_extent.x,sample.box_extent.y,sample.box_extent.z]}
    if abs(sample.origin.x-63850)>10 or abs(sample.origin.y-51450)>10:raise RuntimeError('Engineimport runway coordinate transform mismatch '+str(report['runway_0_bounds']))
    (ROOT/'Saved/Flightline-scene-build.json').write_text(json.dumps(report,indent=2))
    u.log('FLIGHTLINE_SCENE_BUILT '+json.dumps(report))

main()

# Preserve dedicated dark runway surface after importing shared asphalt meshes.
exec((ROOT/'Tools/create_runway_highway_materials.py').read_text(encoding='utf-8-sig'))
