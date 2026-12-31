"""Original analytic, footprint-filtered water environment-reflection shader."""
import unreal as u
E=u.MaterialEditingLibrary

def collection():
    path='/Game/Flightline/Materials/MPC_Water'
    c=u.load_asset(path)
    if not c:
        c=u.AssetToolsHelpers.get_asset_tools().create_asset('MPC_Water','/Game/Flightline/Materials',u.MaterialParameterCollection,u.MaterialParameterCollectionFactoryNew())
        rows=[]
        for name,value in [('WaterWind',u.LinearColor(0,-1,0,0)),('WaterPhase',u.LinearColor(0,0,0,0)),('WaterAnchor',u.LinearColor(0,0,0,0)),('WaterSun',u.LinearColor(.3,.2,.93,1))]:
            p=u.CollectionVectorParameter();p.set_editor_property('parameter_name',name);p.set_editor_property('default_value',value);rows.append(p)
        c.set_editor_property('vector_parameters',rows)
        assert u.EditorAssetLibrary.save_loaded_asset(c,False)
    return c

def water(m,coverage):
    def n(cls):return E.create_material_expression(m,cls)
    def link(a,p,b,q):assert E.connect_material_expressions(a,p,b,q),(p,q)
    c=collection()
    def param(name):
        p=n(u.MaterialExpressionCollectionParameter);p.set_editor_property('collection',c);p.set_editor_property('parameter_name',name);return p
    pos=n(u.MaterialExpressionWorldPosition)
    anchor=param('WaterAnchor');xyz=n(u.MaterialExpressionComponentMask)
    for k,v in dict(r=True,g=True,b=True,a=False).items():xyz.set_editor_property(k,v)
    link(anchor,'',xyz,'');relative=n(u.MaterialExpressionSubtract);link(pos,'',relative,'A');link(xyz,'',relative,'B')
    view=n(u.MaterialExpressionCameraVectorWS)
    cube=n(u.MaterialExpressionTextureObjectParameter);cube.set_editor_property('parameter_name','WaterSky');cube.set_editor_property('texture',u.load_asset('/Game/Flightline/Sky/T_kloppenheim_06_puresky_2k'));cube.set_editor_property('sampler_type',u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    custom=n(u.MaterialExpressionCustom);custom.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT3)
    names=['P','V','Wind','Phases','Sun','Sky','Coverage'];inputs=[]
    for name in names:
        i=u.CustomInput();i.set_editor_property('input_name',name);inputs.append(i)
    custom.set_editor_property('inputs',inputs)
    custom.set_editor_property('code',r'''
[branch] if(Coverage < 0.001) return float3(0,0,0);
float2 p=P.xy*.01;
float2 d=normalize(Wind.gb);
float2 directions[4]={d,float2(d.x*.342020143-d.y*.939692621,d.x*.939692621+d.y*.342020143),float2(-d.y,d.x),float2(d.x*.819152044+d.y*.573576436,-d.x*.573576436+d.y*.819152044)};
float lengths[4]={34,11,3.2,.8};
float heights[4]={.10,.035,.008,.0008};
float footprint=max(length(ddx(p)),length(ddy(p)));
float2 slope=0;float shade=0;
float strength=.15+min(Wind.r,30.0)/12.0;
float phases[4];float filters[4];float2 gradients[4];
[unroll]for(int i=0;i<4;i++){
 float k=6.28318530718/lengths[i];
 filters[i]=1-smoothstep(lengths[i]*.035,lengths[i]*.14,footprint);
 phases[i]=dot(p,directions[i])*k+Phases[i];gradients[i]=directions[i]*k;
}
[unroll]for(int i=0;i<4;i++){
 int j=(i+1)%4;int l=(i+2)%4;
 float phase=phases[i]+.65*filters[j]*sin(phases[j])+.25*filters[l]*sin(phases[l]);
 float2 gradient=gradients[i]+.65*filters[j]*cos(phases[j])*gradients[j]+.25*filters[l]*cos(phases[l])*gradients[l];
 slope+=heights[i]*strength*cos(phase)*filters[i]*gradient;
 shade+=cos(phase)*filters[i]*.012;
}
float3 normal=normalize(float3(-slope,1));
float3 eye=normalize(V);float facing=saturate(dot(normal,eye));
float fresnel=.02037+.97963*pow(1-facing,5);
float3 reflected=reflect(-eye,normal);
float mip=clamp(3.5+log2(1+footprint)*.5,3.5,6);
float3 sky=max(TextureCubeSampleLevel(Sky,SkySampler,reflected,mip).rgb,0);
sky=sky/(1+sky); // Bounded HDR response prevents isolated hot texels glittering.
float day=clamp(Sun.a,0,2);float cloud=saturate(Wind.a);
float ambient=(.018+day*.982)*(1-cloud*.32);
float3 absorbed=float3(.009,.038,.052)*(1+shade)*ambient;
float sunLobe=pow(saturate(dot(reflected,normalize(Sun.xyz))),28);
float3 solar=float3(1,.94,.82)*sunLobe*.22*day*(1-cloud*.85);
return (absorbed*(1-fresnel)+sky*fresnel*ambient+solar)*Coverage;
''')
    for source,out,name in [(relative,'','P'),(view,'','V'),(param('WaterWind'),'','Wind'),(param('WaterPhase'),'','Phases'),(param('WaterSun'),'','Sun'),(cube,'','Sky'),(coverage,'','Coverage')]:link(source,out,custom,name)
    inverse=n(u.MaterialExpressionEyeAdaptationInverse);names=E.get_material_expression_input_names(inverse);link(custom,'',inverse,str(names[0]));return inverse
