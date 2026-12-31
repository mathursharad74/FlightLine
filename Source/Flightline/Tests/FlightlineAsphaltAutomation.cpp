#if WITH_DEV_AUTOMATION_TESTS && WITH_EDITOR
#include "Misc/AutomationTest.h"
#include "Engine/Texture2D.h"
#include "Materials/Material.h"
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlineAsphaltSafety,"Flightline.Scenery.AsphaltMipSafety",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FFlightlineAsphaltSafety::RunTest(const FString&){
 for(const TCHAR* Name:{TEXT("T_AsphaltAggregate"),TEXT("T_AsphaltMacro"),TEXT("T_RunwayRubber"),TEXT("T_RunwayPaving")}){auto* T=LoadObject<UTexture2D>(nullptr,*FString::Printf(TEXT("/Game/Flightline/Textures/%s.%s"),Name,Name));if(TestNotNull(TEXT("Real cooked asphalt source texture exists"),T)){TestTrue(TEXT("Full source texture resolution"),T->Source.GetSizeX()>=512);TestEqual(TEXT("Averaged mip chain suppresses distant grain shimmer"),int(T->MipGenSettings),int(TMGS_SimpleAverage));}}
 auto* M=LoadObject<UMaterial>(nullptr,TEXT("/Game/Flightline/Materials/M_HighwayAsphalt.M_HighwayAsphalt"));if(TestNotNull(TEXT("Textured highway material exists"),M)){float V=0;TestTrue(TEXT("Warm-proxy road publication mask retained"),M->GetScalarParameterValue(FMaterialParameterInfo(TEXT("RoadVisible")),V)&&V==1);TestEqual(TEXT("Binary visibility, no transparency sorting"),M->GetBlendMode(),BLEND_Masked);}
 auto* R=LoadObject<UMaterial>(nullptr,TEXT("/Game/Flightline/Materials/M_RunwayAsphalt.M_RunwayAsphalt"));if(TestNotNull(TEXT("Textured runway material exists"),R)){float V=-1;TestTrue(TEXT("Rubber wear only enabled on normalized runway surfaces"),R->GetScalarParameterValue(FMaterialParameterInfo(TEXT("RunwayWear")),V)&&V==0);}
 auto* Paint=LoadObject<UMaterial>(nullptr,TEXT("/Game/Flightline/Materials/M_RunwayPaint.M_RunwayPaint"));if(TestNotNull(TEXT("Dedicated opaque worn paint material exists"),Paint)){TestEqual(TEXT("No translucent paint sorting"),Paint->GetBlendMode(),BLEND_Opaque);}
 if(R){FLinearColor D;TestTrue(TEXT("Runway physical scale vector available"),R->GetVectorParameterValue(FMaterialParameterInfo(TEXT("RunwayDimensions")),D)&&D.R>0&&D.G>0);}
 return true;
}
#endif

