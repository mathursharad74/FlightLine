from pathlib import Path
import sys,json,math
r=Path(__file__).resolve().parents[1];p=r/'Source/Flightline/FlightlineMissionMenu.cpp';s=p.read_text(encoding='utf-8');needle=' if(!FilteredCityChoices.Contains(SelectedCityChoice))SelectedCityChoice=FilteredCityChoices.Num()?FilteredCityChoices[0]:nullptr;';replacement=''' TArray<FString> NameTerms;for(const auto& Term:Terms){const FString Code=Term.ToUpper();if(Code!=TEXT("MA")&&Code!=TEXT("NY")&&Code!=TEXT("VT")&&Code!=TEXT("CT")&&Code!=TEXT("RI")&&Code!=TEXT("NH")&&Code!=TEXT("QC"))NameTerms.Add(Term);}const FString NameQuery=FString::Join(NameTerms,TEXT(" "));
 auto Exact=[&](const TSharedPtr<FFlightlineCityChoice>& Choice){const FString Name=Choice->Label.Mid(5);return !NameQuery.IsEmpty()&&(Name.Equals(NameQuery,ESearchCase::IgnoreCase)||Name.StartsWith(NameQuery+TEXT(" ("),ESearchCase::IgnoreCase));};
 FilteredCityChoices.StableSort([&](const TSharedPtr<FFlightlineCityChoice>& A,const TSharedPtr<FFlightlineCityChoice>& B){const bool EA=Exact(A),EB=Exact(B);return EA!=EB?EA:A->Label<B->Label;});
 if(FilteredCityChoices.Num()&&Exact(FilteredCityChoices[0]))SelectedCityChoice=FilteredCityChoices[0];else if(!FilteredCityChoices.Contains(SelectedCityChoice))SelectedCityChoice=FilteredCityChoices.Num()?FilteredCityChoices[0]:nullptr;''';assert needle in s;s=s.replace(needle,replacement);p.write_text(s,encoding='utf-8')
p=r/'Source/Flightline/FlightlineTownAutomation.cpp';s=p.read_text(encoding='utf-8-sig').replace('TEXT("MA / Lexington"),','TEXT("MA / East Lexington"),TEXT("MA / Lexington"),',1).replace('Pawn->FilteredCityChoices.Num(),1','Pawn->FilteredCityChoices.Num(),2').replace('Pawn->FilteredCityChoices.Num(),4','Pawn->FilteredCityChoices.Num(),5');p.write_text(s,encoding='utf-8')
p=r/'Source/Flightline/FlightlineRegionalTerrain.cpp';s=p.read_text(encoding='utf-8-sig');s=s.replace('E->ShoreFile=CityRoot/Shore;}}}', 'E->ShoreFile=CityRoot/Shore;bool SeaLevel=false;if(O->TryGetBoolField(TEXT("sea_level_water"),SeaLevel)&&SeaLevel)E->SeaCoast=true;}}}');s=s.replace('D->HasShore&&D->SeaCoast||!(D->Sea[','D->HasShore||!(D->Sea[')
needle=' E.SeaCoast=false;H.Init(174,H.Num());';assert needle in s;s=s.replace(needle,' E.SeaCoast=false;auto FineWater=UFlightlineRegionalTerrain::Prepare(E,75);TestTrue(TEXT("Fine inland coverage retains finite water triangles instead of coarse grid holes"),FineWater->Chunks.Num()>0&&FineWater->Chunks[0].I.Num()>0);\n'+needle);p.write_text(s,encoding='utf-8')
sys.path.insert(0,str(r/'Tools/CityPython'));import numpy as np
root=r/'SceneryRuntime/RegionalCities/Ground';g=json.loads((root/'index.json').read_text(encoding='utf-8'));rows={tuple(x['key']):x for x in g['tiles']};vp=root/'visuals-index.json';v=json.loads(vp.read_text(encoding='utf-8'));count=0
for q in v['tiles']:
 row=rows.get(tuple(q['key']))
 if not row:continue
 h=np.fromfile(root/row['file'],dtype='<f4');mask=np.fromfile(root/row['landmask_file'],dtype='uint8');water=h[(mask==0)&np.isfinite(h)]
 if len(water)>=16 and -.25<=float(np.median(water))<=.25:q.update(sea_level_water=True,sea_level_evidence='Median measured native water height within25cm of modeled sea level; sea apron only, source heights unchanged');count+=1
vp.write_text(json.dumps(v,indent=2),encoding='utf-8');print('Fine sea-level coverage enabled for',count,'supplemental tiles')
# Preserve the observed bad menu/stepped-coast evidence.
o=r/'Saved/Validation/AllTowns-20261215';old=o/'Before-ExactSearch-CoastFix';old.mkdir(exist_ok=True)
import shutil
for rel in ['Menu/city-menu.json','Rendered/QC-Kangiqsujuaq.png','Rendered/QC-Kangiqsujuaq.json','Rendered/QC-Perce.png','Rendered/QC-Perce.json']:
 f=o/rel
 if f.exists():shutil.copy2(f,old/f.name)
