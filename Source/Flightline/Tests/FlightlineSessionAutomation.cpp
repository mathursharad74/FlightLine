#include "Misc/AutomationTest.h"
#include "FlightlineSessionSettings.h"
#include "FlightlinePawn.h"
#include "FlightlineDogfight.h"
#include "Dom/JsonObject.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformFileManager.h"
#include "GenericPlatform/GenericPlatformFile.h"
#include "Camera/CameraComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include <limits>

#if WITH_DEV_AUTOMATION_TESTS
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlineSessionAutomation,"Flightline.Session.ValidatedPersistence",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FFlightlineSessionAutomation::RunTest(const FString&)
{
 FFlightlineSessionSettings Original;Original.Mission=TEXT("runway");Original.FieldOfView=102;Original.SetWeatherPreset(2);
 FFlightlineSessionSettings Out;FString Error;
 TestTrue(TEXT("Valid settings accepted"),FFlightlineSessionSettings::FromJson(Original.ToJson(),Out,Error));
 TestEqual(TEXT("Mission restored"),Out.Mission,Original.Mission);TestEqual(TEXT("FOV restored"),Out.FieldOfView,102.f);TestEqual(TEXT("Snow restored"),Out.Snow,.7f);
 auto Invalid=Original.ToJson();Invalid->SetNumberField(TEXT("qnh_hpa"),849);
 TestFalse(TEXT("Out of range pressure rejected"),FFlightlineSessionSettings::FromJson(Invalid,Out,Error));
 TestEqual(TEXT("Invalid packet never partially mutates destination"),Out.Pressure,Original.Pressure);
 Invalid=Original.ToJson();Invalid->RemoveField(TEXT("visibility_km"));TestFalse(TEXT("Missing field rejected"),FFlightlineSessionSettings::FromJson(Invalid,Out,Error));
 Invalid=Original.ToJson();Invalid->SetNumberField(TEXT("schema_version"),2);TestFalse(TEXT("Unknown major version rejected"),FFlightlineSessionSettings::FromJson(Invalid,Out,Error));
 Invalid=Original.ToJson();Invalid->SetStringField(TEXT("mission"),TEXT("unknown"));TestFalse(TEXT("Unknown mission rejected"),FFlightlineSessionSettings::FromJson(Invalid,Out,Error));
 Invalid=Original.ToJson();Invalid->SetNumberField(TEXT("wind_speed_kts"),std::numeric_limits<double>::infinity());TestFalse(TEXT("Nonfinite rejected"),FFlightlineSessionSettings::FromJson(Invalid,Out,Error));
 const FString Dir=FPaths::ProjectSavedDir()/TEXT("Automation/Session")/FGuid::NewGuid().ToString();
 const FString Path=Dir/TEXT("session.json");
 TestTrue(TEXT("Save into new folder"),Original.Save(Path,Error));
 TestTrue(TEXT("Read saved file"),FFlightlineSessionSettings::Load(Path,Out,Error));TestEqual(TEXT("Persisted mission"),Out.Mission,Original.Mission);
 auto Changed=Original;Changed.Mission=TEXT("freeflight");TestTrue(TEXT("Replace valid preferences"),Changed.Save(Path,Error));
 TestTrue(TEXT("Previous valid preferences retained"),FFlightlineSessionSettings::Load(Path+TEXT(".previous"),Out,Error));TestEqual(TEXT("Backup has original mission"),Out.Mission,Original.Mission);
 Changed.Visibility=0;TestFalse(TEXT("Invalid save refused before replace"),Changed.Save(Path,Error));
 TestTrue(TEXT("Accepted file survives refused save"),FFlightlineSessionSettings::Load(Path,Out,Error));TestEqual(TEXT("Accepted replacement unchanged"),Out.Mission,FString(TEXT("freeflight")));
 FPlatformFileManager::Get().GetPlatformFile().SetReadOnly(*Path,true);
 TestFalse(TEXT("Failed replacement is reported"),Original.Save(Path,Error));
 FPlatformFileManager::Get().GetPlatformFile().SetReadOnly(*Path,false);
 TestTrue(TEXT("Failed replacement preserves accepted file"),FFlightlineSessionSettings::Load(Path,Out,Error));TestEqual(TEXT("No delete-before-move gap on failure"),Out.Mission,FString(TEXT("freeflight")));
 const FString Oversized=Dir/TEXT("oversized.json");FFileHelper::SaveStringToFile(FString::ChrN(16385,TEXT(' ')),*Oversized,FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
 TestFalse(TEXT("Oversized settings rejected before parsing"),FFlightlineSessionSettings::Load(Oversized,Out,Error));IFileManager::Get().Delete(*Oversized);
 FFileHelper::SaveStringToFile(TEXT("{broken"),*Path);TestFalse(TEXT("Damaged JSON rejected"),FFlightlineSessionSettings::Load(Path,Out,Error));TestEqual(TEXT("Damaged load preserves destination"),Out.Mission,FString(TEXT("freeflight")));
 TestFalse(TEXT("Missing file rejected"),FFlightlineSessionSettings::Load(Dir/TEXT("absent.json"),Out,Error));
 // Delete only files created by this uniquely named fixture.
 IFileManager::Get().Delete(*Path);IFileManager::Get().Delete(*(Path+TEXT(".previous")));IFileManager::Get().DeleteDirectory(*Dir,false,false);
 return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlineMissionAutomation,"Flightline.Session.MissionLifecycle",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FFlightlineMissionAutomation::RunTest(const FString&)
{
 const auto Options=UWorld::InitializationValues().AllowAudioPlayback(false).CreatePhysicsScene(false).CreateNavigation(false).CreateAISystem(false);
 UWorld* World=UWorld::CreateWorld(EWorldType::Game,false,NAME_None,nullptr,true,ERHIFeatureLevel::Num,&Options);GEngine->CreateNewWorldContext(EWorldType::Game).SetCurrentWorld(World);
 auto* P=World->SpawnActor<AFlightlinePawn>();
 if(!TestNotNull(TEXT("Pawn"),P)){World->DestroyWorld(false);GEngine->DestroyWorldContext(World);return false;}
 P->bReady=true;P->bPaused=false;P->ToggleMissionMenu();P->Pause();P->ToggleFreeLook();
 TestTrue(TEXT("Mission menu pauses"),P->bPaused);TestTrue(TEXT("Cursor remains released"),P->bMouseReleased);TestFalse(TEXT("Capture blocked while menu open"),P->bLooking);
 TestFalse(TEXT("Held trigger suppressed in menu"),P->FilterGunTrigger(true));
 P->ToggleMissionMenu();P->bPaused=false;
 TestFalse(TEXT("Held trigger cannot fire upon resume"),P->FilterGunTrigger(true));
 TestFalse(TEXT("Release rearms without a shot"),P->FilterGunTrigger(false));TestTrue(TEXT("New press can fire"),P->FilterGunTrigger(true));
 P->ToggleMouseCapture();P->bPaused=false;TestFalse(TEXT("Cursor/focus pause latches held trigger"),P->FilterGunTrigger(true));
 P->Camera->SetFieldOfView(100);P->SelectedMission=TEXT("freeflight");P->SetWeatherPreset(1);P->PrepareMission();
 TestTrue(TEXT("Prepare remains paused until explicit Fly"),P->bPaused);TestFalse(TEXT("Wait for matching reset ACK"),P->bReady);TestFalse(TEXT("Menu closes"),P->bMissionOpen);
 TestFalse(TEXT("Freeflight clears enemy"),P->Dogfight->IsActive());TestEqual(TEXT("View preference survives reset"),P->Camera->FieldOfView,100.f);TestEqual(TEXT("Rain preserved"),P->RainLevel,.65f);
 TestEqual(TEXT("Mission retained"),P->CaptureSession().Mission,FString(TEXT("freeflight")));
 P->SelectedMission=TEXT("runway");P->PrepareMission();TestEqual(TEXT("Runway uses ground preset"),P->PendingReset->GetStringField(TEXT("mode")),FString(TEXT("runway")));TestEqual(TEXT("Runway gear down"),P->Gear,1.f);
 P->SelectedMission=TEXT("dogfight");P->PrepareMission();TestEqual(TEXT("Combat uses airborne preset"),P->PendingReset->GetStringField(TEXT("mode")),FString(TEXT("airborne")));
 TestTrue(TEXT("No preference writes during unit test"),!P->bPersistSession);
 World->DestroyWorld(false);GEngine->DestroyWorldContext(World);return true;
}
#endif
