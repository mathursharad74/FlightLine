#include "FlightlineCockpit.h"
#include "Engine/World.h"
#include "Engine/Engine.h"
#include "Components/StaticMeshComponent.h"
#include "ProceduralMeshComponent.h"
#include "Misc/AutomationTest.h"
#include "Engine/CanvasRenderTarget2D.h"
#include "Materials/Material.h"
#if WITH_DEV_AUTOMATION_TESTS
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlineFighterCockpitAutomation,TEXT("Flightline.Fighter.CockpitConstruction"),EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FFlightlineFighterCockpitAutomation::RunTest(const FString&){
 auto Options=UWorld::InitializationValues().AllowAudioPlayback(false).CreatePhysicsScene(false).CreateNavigation(false).CreateAISystem(false);
 auto* W=UWorld::CreateWorld(EWorldType::Game,false,NAME_None,nullptr,true,ERHIFeatureLevel::Num,&Options);if(!W)return false;
 GEngine->CreateNewWorldContext(EWorldType::Game).SetCurrentWorld(W);
 auto* A=W->SpawnActor<AActor>();auto* Root=NewObject<USceneComponent>(A);A->SetRootComponent(Root);Root->RegisterComponent();
 auto* Cockpit=NewObject<UFlightlineCockpit>(A);Cockpit->RegisterComponent();Cockpit->SetFighter(true);Cockpit->Initialize(Root);
 TArray<UProceduralMeshComponent*> Meshes;A->GetComponents(Meshes);bool Tub=false;
 for(auto* M:Meshes)if(M->GetName()==TEXT("ContinuousFighterTub")){Tub=true;auto* S=M->GetProcMeshSection(0);TestNotNull(TEXT("Closed lower shell mesh exists"),S);if(S){TestTrue(TEXT("Curved shell has dense smooth sections"),S->ProcVertexBuffer.Num()>=130);for(const auto& V:S->ProcVertexBuffer)TestFalse(TEXT("Shell vertices finite"),V.Position.ContainsNaN());}TestNotNull(TEXT("Explicit shell material"),M->GetMaterial(0));}
 TestTrue(TEXT("Continuous fighter tub replaces civilian cabin"),Tub);
 TArray<UStaticMeshComponent*> Parts;A->GetComponents(Parts);int Screens=0;
 for(auto* P:Parts){if(P->GetStaticMesh()&&P->GetStaticMesh()->GetName()==TEXT("Plane")){++Screens;TestNotNull(TEXT("Live displays have explicit material"),P->GetMaterial(0));}TestFalse(TEXT("Parts have finite transforms"),P->GetRelativeTransform().ContainsNaN());}
 TestEqual(TEXT("Separate panel and aircraft-fixed HUD displays"),Screens,2);
 auto* HUD=LoadObject<UMaterial>(nullptr,TEXT("/Game/Flightline/Materials/M_FighterHUD.M_FighterHUD"));
 if(TestNotNull(TEXT("Dedicated HUD material exists"),HUD)){TestEqual(TEXT("HUD uses continuous alpha, not hard alpha mask"),HUD->GetBlendMode(),BLEND_Translucent);TestFalse(TEXT("Thin HUD retains temporal history instead of responsive rejection"),bool(HUD->bEnableResponsiveAA));TestTrue(TEXT("HUD writes moving-surface velocity"),bool(HUD->bOutputTranslucentVelocity));TestFalse(TEXT("HUD preserves scene depth occlusion"),bool(HUD->bDisableDepthTest));}
 if(TestNotNull(TEXT("HUD target allocated"),Cockpit->JetHUD)){auto* Before=Cockpit->JetHUD;Cockpit->TickComponent(1.f/90,LEVELTICK_All,nullptr);TestTrue(TEXT("HUD updates reuse the target object"),Before==Cockpit->JetHUD);TestFalse(TEXT("HUD redraw is clean after drawing"),Cockpit->bHUDDirty);Cockpit->TickComponent(1.f/90,LEVELTICK_All,nullptr);TestFalse(TEXT("Unchanged paused HUD does not schedule another redraw"),Cockpit->bHUDDirty);Cockpit->Update(300,5000,0,7500,100,0,0,1,0,40,0,0);TestTrue(TEXT("Changed flight attitude schedules HUD redraw"),Cockpit->bHUDDirty);Cockpit->TickComponent(1.f/90,LEVELTICK_All,nullptr);TestFalse(TEXT("Telemetry update is consumed by HUD draw"),Cockpit->bHUDDirty);}

 if(TestNotNull(TEXT("Cockpit side-stick pivot exists"),Cockpit->FighterStickPivot)){
  Cockpit->Update(300,5000,0,7500,100,0,0,1,0,40,1,1);Cockpit->TickComponent(1.f/90,LEVELTICK_All,nullptr);
  TestTrue(TEXT("Full pitch command visibly moves side-stick"),FMath::IsNearlyEqual(Cockpit->FighterStickPivot->GetRelativeRotation().Pitch,12.,.01));
  TestTrue(TEXT("Full roll command visibly moves side-stick"),FMath::IsNearlyEqual(Cockpit->FighterStickPivot->GetRelativeRotation().Roll,12.,.01));
  const FVector Tip=Cockpit->FighterStickPivot->GetRelativeTransform().TransformVector(FVector(0,0,20));TestTrue(TEXT("Stick moves aft when pulling"),Tip.X<0);TestTrue(TEXT("Stick moves right with right roll"),Tip.Y>0);
 }
 GEngine->DestroyWorldContext(W);W->DestroyWorld(false);return true;
}
#endif
