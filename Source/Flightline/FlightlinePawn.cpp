#include "FlightlineCloudScenery.h"
#include "FlightlinePawn.h"
#include "FlightlineCockpit.h"
#include "FlightlineRoadTraffic.h"
#include "FlightlineRoadSurface.h"
#include "FlightlineAircraftAudio.h"
#include "FlightlineWeather.h"
#include "FlightlineRunwayLights.h"
#include "FlightlineAirports.h"
#include "FlightlineTerrainElevation.h"
#include "FlightlineTerrainScenery.h"
#include "FlightlineRegionalTerrain.h"
#include "FlightlineLandmarks.h"
#include "FlightlineRouteGuides.h"
#include "FlightlineCityScenery.h"
#include "FlightlineGeodesy.h"
#include "FlightlineVegetation.h"
#include "FlightlineJoystick.h"
#include "FlightlineDogfight.h"
#include "GameFramework/PlayerInput.h"
#include "FlightlineMiniMap.h"
#include "FlightlineWaterAppearance.h"
#include "FlightlineEnemyF16.h"
#include "FlightlineValidationDriver.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Camera/CameraComponent.h"
#include "Components/SceneComponent.h"
#include "Components/InputComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/LineBatchComponent.h"
#include "GameFramework/PlayerController.h"
#include "Engine/StaticMesh.h"
#include "Sockets.h"
#include "SocketSubsystem.h"
#include "IPAddress.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"
#include "Misc/Paths.h"
#include "HAL/FileManager.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/SOverlay.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Text/STextBlock.h"
#include "UObject/ConstructorHelpers.h"
#include "HAL/PlatformApplicationMisc.h"

AFlightlinePawn::AFlightlinePawn() {
 PrimaryActorTick.bCanEverTick=true;
 RootComponent=CreateDefaultSubobject<USceneComponent>(TEXT("AircraftBody"));
 MiniMap=CreateDefaultSubobject<UFlightlineMiniMap>(TEXT("PositionMap"));
 CreateDefaultSubobject<UFlightlineWaterAppearance>(TEXT("WaterAppearance"));
 HeadMount=CreateDefaultSubobject<USceneComponent>(TEXT("IndependentHeadMount"));
 HeadMount->SetupAttachment(RootComponent);
 // Pilot eye relative to aircraft CG; view movements never drive aircraft attitude.
 HeadMount->SetRelativeLocation(FVector(-10,-23,75));
 Camera=CreateDefaultSubobject<UCameraComponent>(TEXT("PilotCamera"));
 Camera->SetupAttachment(HeadMount); Camera->SetFieldOfView(85);
 Camera->bUsePawnControlRotation=false;Camera->bLockToHmd=false;
 bUseControllerRotationPitch=bUseControllerRotationYaw=bUseControllerRotationRoll=false;
 AutoPossessPlayer=EAutoReceiveInput::Player0;
 Cockpit=CreateDefaultSubobject<UFlightlineCockpit>(TEXT("C170Cockpit"));
 CreateDefaultSubobject<UFlightlineValidationDriver>(TEXT("ValidationDriver"));
 RoadSurface=CreateDefaultSubobject<UFlightlineRoadSurface>(TEXT("MappedRoadSurface"));
 RoadTraffic=CreateDefaultSubobject<UFlightlineRoadTraffic>(TEXT("MovingRoadTraffic"));
 AircraftAudio=CreateDefaultSubobject<UFlightlineAircraftAudio>(TEXT("AircraftAudio"));
 TerrainElevation=CreateDefaultSubobject<UFlightlineTerrainElevation>(TEXT("TerrainElevation"));
 LandmarkLabels=CreateDefaultSubobject<UFlightlineLandmarks>(TEXT("LandmarkLabels"));
 RouteGuides=CreateDefaultSubobject<UFlightlineRouteGuides>(TEXT("MontrealRouteGuides"));
 CityScenery=CreateDefaultSubobject<UFlightlineCityScenery>(TEXT("RegionalCities"));
 RegionalTerrain=CreateDefaultSubobject<UFlightlineRegionalTerrain>(TEXT("GeographicRegionalTerrain"));
 TerrainScenery=CreateDefaultSubobject<UFlightlineTerrainScenery>(TEXT("MeasuredTerrainScenery"));
 TerrainScenery->SetElevationComponent(TerrainElevation);
 RunwayLights=CreateDefaultSubobject<UFlightlineRunwayLights>(TEXT("RunwayLights"));
 Airports=CreateDefaultSubobject<UFlightlineAirports>(TEXT("RegionalAirports"));
 WeatherEffects=CreateDefaultSubobject<UFlightlineWeather>(TEXT("WeatherEffects"));
 WeatherEffects->SetViewComponent(Camera);
 Vegetation=CreateDefaultSubobject<UFlightlineVegetation>(TEXT("Vegetation"));
 Joystick=CreateDefaultSubobject<UFlightlineJoystick>(TEXT("FlightJoystick"));
 Dogfight=CreateDefaultSubobject<UFlightlineDogfight>(TEXT("Dogfight"));
}
void AFlightlinePawn::BeginPlay() {
 FlightlineCloud::Initialize();Super::BeginPlay(); bGraphicsFixture=FParse::Param(FCommandLine::Get(),TEXT("FlightlineCapture"))||FParse::Param(FCommandLine::Get(),TEXT("FlightlineBenchmark")); Cockpit->SetFighter(true);Cockpit->Initialize(RootComponent);
 InitializeSceneLighting();
 FlightlineEnemyF16::BuildPilotExterior(this,RootComponent,&FlightControlSurfaces);
 bLiveFlightBenchmark=FParse::Param(FCommandLine::Get(),TEXT("FlightlineLiveFlightBenchmark"));
 bAutomationPilot=FFlightlineJoystickMapping::UseAutomationPilot(bLiveFlightBenchmark,FParse::Param(FCommandLine::Get(),TEXT("unattended")),FParse::Param(FCommandLine::Get(),TEXT("FlightlineAutomationPilot")));
 if(bAutomationPilot)UE_LOG(LogTemp,Log,TEXT("AUTOMATION_PILOT primary_axes=neutral calibration_unchanged=1 normal_play=0"));
 bJoystickValidation=FParse::Param(FCommandLine::Get(),TEXT("FlightlineJoystickValidation"));
 bDogfightValidation=FParse::Param(FCommandLine::Get(),TEXT("FlightlineDogfightValidation"));
 bEnemyShowcase=FParse::Param(FCommandLine::Get(),TEXT("FlightlineEnemyShowcase"));
 SetActorLocation(FVector(-70600,3400,60000));
 TerrainScenery->PrimeAt(34,-706);
 auto Ground=[this](float E,float N,float& H){return TerrainScenery&&TerrainScenery->TryRenderedHeight(E,N,H);};
 RoadSurface->SetGroundSampler(Ground);RoadSurface->PrimeAt(34,-706);
 RoadTraffic->SetGroundSampler(Ground);
 RoadTraffic->SetRoadSurfaceSampler([this](float E,float N,float& H){return RoadSurface&&RoadSurface->TrySurfaceHeight(E,N,H);});
 RunwayLights->SetGroundSampler(Ground);Airports->SetGroundSampler(Ground);Vegetation->SetElevationSampler(Ground);
 WeatherEffects->SetWetnessSink([this](float Wetness){if(TerrainScenery)TerrainScenery->SetWeatherWetness(Wetness);});
 StartDynamics(); ResetAirborne();
 const TCHAR* Cmd=FCommandLine::Get();
 const bool FreeFixture=bGraphicsFixture||bLiveFlightBenchmark||bJoystickValidation||FParse::Param(Cmd,TEXT("FlightlineFreeFlight"))||FParse::Param(Cmd,TEXT("FlightlineWeatherValidation"))||FParse::Param(Cmd,TEXT("FlightlineWeatherMenuValidation"))||FParse::Param(Cmd,TEXT("FlightlineTrafficValidation"))||FParse::Param(Cmd,TEXT("FlightlineVegetationValidation"))||FParse::Param(Cmd,TEXT("FlightlineRunwayLightValidation"))||FParse::Param(Cmd,TEXT("FlightlineCloudBenchmark"));
 bPersistSession=!FParse::Param(Cmd,TEXT("unattended"))&&!bGraphicsFixture&&!bLiveFlightBenchmark&&!bJoystickValidation&&!bDogfightValidation&&!bEnemyShowcase;
 LoadSession();
 FString AirportReview;if(FParse::Value(Cmd,TEXT("FlightlineAirportReview="),AirportReview)){RainLevel=SnowLevel=CloudLevel=0;VisibilityKm=80;}
 if(bPersistSession&&SelectedMission==TEXT("runway")){const float Fov=Camera->FieldOfView;ResetRunway();Camera->SetFieldOfView(Fov);}
 if(bDogfightValidation||(!FreeFixture&&SelectedMission==TEXT("dogfight")))Dogfight->Arm();
 SetMouseReleased(true);
 if(!bGraphicsFixture)if(auto* Viewport=GetWorld()->GetGameViewport()){
  ExitWidget=SNew(SOverlay)
   +SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Top).Padding(0,61,0,0)
   [SNew(SBorder).Visibility_Lambda([this](){return bPaused?EVisibility::SelfHitTestInvisible:EVisibility::Collapsed;}).Padding(FMargin(12,5))
    .BorderBackgroundColor(FLinearColor(.02f,.035f,.05f,.92f))
    [SNew(STextBlock).Text_Lambda([this](){if(VR.bRequested&&!VR.bReady)return FText::FromString(VRStatus);return FText::FromString(bReady?(bJoystickConnected?TEXT("PAUSED  |  Joystick connected  |  Fly, P, or button 2"):TEXT("PAUSED  |  Joystick not detected  |  Fly or P for keyboard flight")):DynamicsStatus);})]]
   +SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(16)
   [SNew(SHorizontalBox)
    +SHorizontalBox::Slot().AutoWidth().Padding(4,0)
    [SNew(SButton).IsFocusable(false).IsEnabled_Lambda([this](){return !IsMenuOpen()&&(bReady||CanRetryDynamics());})
     .ContentPadding(FMargin(14,10)).OnClicked_Lambda([this](){Pause();return FReply::Handled();})
     [SNew(STextBlock).Text_Lambda([this](){return FText::FromString(bReady?(bPaused?TEXT("Fly (P)"):TEXT("Pause (P)")):CanRetryDynamics()?TEXT("Retry flight solver"):TEXT("Starting solver"));})]]
    +SHorizontalBox::Slot().AutoWidth().Padding(4,0)
    [SNew(SButton).IsFocusable(false).ContentPadding(FMargin(14,10)).OnClicked_Lambda([this](){AdjustZoom(-5);return FReply::Handled();})
     [SNew(STextBlock).Text(FText::FromString(TEXT("Zoom in (Q)")))]]
    +SHorizontalBox::Slot().AutoWidth().Padding(4,0)
    [SNew(SButton).IsFocusable(false).ContentPadding(FMargin(14,10)).OnClicked_Lambda([this](){AdjustZoom(5);return FReply::Handled();})
     [SNew(STextBlock).Text(FText::FromString(TEXT("Zoom out (A)")))]]
    +SHorizontalBox::Slot().AutoWidth().Padding(4,0)
    [SNew(SButton).IsFocusable(false).ContentPadding(FMargin(14,10)).OnClicked_Lambda([this](){ToggleMissionMenu();return FReply::Handled();})
     [SNew(STextBlock).Text(FText::FromString(TEXT("Mission (F2)")))]]
    +SHorizontalBox::Slot().AutoWidth().Padding(4,0)
    [SNew(SButton).IsFocusable(false).ContentPadding(FMargin(14,10)).OnClicked_Lambda([this](){ToggleVR();return FReply::Handled();})
     [SNew(STextBlock).Text_Lambda([this](){return FText::FromString(VR.bRequested?TEXT("Desktop (F10)"):TEXT("Quest USB VR (F10)"));})]]
    +SHorizontalBox::Slot().AutoWidth().Padding(4,0)
    [SNew(SButton).IsFocusable(false).ContentPadding(FMargin(14,10)).OnClicked_Lambda([this](){ToggleCredits();return FReply::Handled();})
     [SNew(STextBlock).Text(FText::FromString(TEXT("Credits (F1)")))]]
    +SHorizontalBox::Slot().AutoWidth().Padding(4,0)
    [SNew(SButton).IsFocusable(false).ContentPadding(FMargin(18,10))
    .OnClicked_Lambda([this](){ExitGame();return FReply::Handled();})
    [SNew(STextBlock).Text(FText::FromString(TEXT("Exit")))]]];
  Viewport->AddViewportWidgetContent(ExitWidget.ToSharedRef(),100);
  InstallWeatherMenu();InstallCredits();InstallMissionMenu();
  if(bPersistSession)ToggleMissionMenu();
 }
 InitializeVR();
 InitializeDesktopPacing();
}
void AFlightlinePawn::StartDynamics() {
 LastDynamicsStart=FPlatformTime::Seconds();
 FString Root=FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("FdmRuntime"));
 if(!FPaths::FileExists(Root/TEXT("python/python.exe"))) Root=FPaths::ConvertRelativePathToFull(FString(FPlatformProcess::BaseDir())/TEXT("FdmRuntime"));
 const FString Python=Root/TEXT("python/python.exe");
 if(!FPaths::FileExists(Python)) {DynamicsStatus=TEXT("Missing FdmRuntime/python/python.exe"); return;}
 ISocketSubsystem* Net=ISocketSubsystem::Get(PLATFORM_SOCKETSUBSYSTEM);
 Socket=Net->CreateSocket(NAME_DGram,TEXT("Flightline localhost JSBSim"),false);
 auto Local=Net->CreateInternetAddr(); bool Valid=false; Local->SetIp(TEXT("127.0.0.1"),Valid); Local->SetPort(0);
 if(!Socket || !Valid || !Socket->Bind(*Local)) {DynamicsStatus=TEXT("Cannot bind flight dynamics UDP socket");StopDynamics(false);return;}
 Socket->SetNonBlocking(true);
 Destination=Net->CreateInternetAddr(); Destination->SetIp(TEXT("127.0.0.1"),Valid);
 const int32 Port=49000+FPlatformProcess::GetCurrentProcessId()%10000; Destination->SetPort(Port);
 const FString Args=FString::Printf(TEXT("\"%s\" --port %d"),*(Root/TEXT("backend.py")),Port);
 Backend=FPlatformProcess::CreateProc(*Python,*Args,false,true,true,nullptr,0,*Root,nullptr);
 DynamicsStatus=Backend.IsValid()?TEXT("Starting JSBSim F-16 approximation"):TEXT("JSBSim could not start");
}
bool AFlightlinePawn::CanRetryDynamics(){
 return !bReady&&FPlatformTime::Seconds()-LastDynamicsStart>4&&(!Backend.IsValid()||Age>3||!FPlatformProcess::IsProcRunning(Backend));
}
void AFlightlinePawn::StopDynamics(bool Terminate){
 if(Backend.IsValid()){
  if(Terminate&&FPlatformProcess::IsProcRunning(Backend))FPlatformProcess::TerminateProc(Backend);
  FPlatformProcess::CloseProc(Backend);Backend.Reset();
 }
 if(Socket){Socket->Close();ISocketSubsystem::Get(PLATFORM_SOCKETSUBSYSTEM)->DestroySocket(Socket);Socket=nullptr;}
 Destination.Reset();
}
void AFlightlinePawn::Send(const TSharedRef<FJsonObject>& Message) {
 if(!Socket || !Destination.IsValid()) return;
 FString Text; auto Writer=TJsonWriterFactory<>::Create(&Text); FJsonSerializer::Serialize(Message,Writer);
 FTCHARToUTF8 Bytes(*Text); int32 Sent=0; Socket->SendTo(reinterpret_cast<const uint8*>(Bytes.Get()),Bytes.Length(),Sent,*Destination);
}
void AFlightlinePawn::CycleRouteDestination(){if(RouteGuides)RouteGuides->CycleDestination();}
void AFlightlinePawn::ToggleRouteGuides(){if(RouteGuides)RouteGuides->Toggle();}
void AFlightlinePawn::ToggleLandmarks(){if(LandmarkLabels)LandmarkLabels->Toggle();}
void AFlightlinePawn::NextRegionalStart(){CityStartId=0;if(!RegionalTerrain||!RegionalTerrain->IsReady())return;RegionalStartIndex=(RegionalStartIndex+1)%7;ResetAircraft(false);}
void AFlightlinePawn::ResetAircraft(bool Ground) {
 StopDogfight();
 bJoystickThrottleArmed=false;bJoystickThrottleSeeded=false;
 ++ResetID; bReady=false; bPaused=true; bGunTriggerBlocked=true; SendAge=1; Age=0; Flaps=0; bManualFlaps=false; Elevator=Aileron=Rudder=0;
 PendingReset=MakeShared<FJsonObject>(); PendingReset->SetStringField(TEXT("action"),TEXT("reset"));
 PendingReset->SetStringField(TEXT("mode"),Ground?TEXT("runway"):TEXT("airborne"));
 PendingReset->SetNumberField(TEXT("reset_id"),ResetID);
 if(RegionalTerrain&&RegionalTerrain->IsReady())PendingReset->SetStringField(TEXT("coordinate_mode"),TEXT("wgs84-aeqd-orthometric-v2"));
 const TCHAR* RegionNames[]={TEXT("Boston"),TEXT("Greylock"),TEXT("Washington"),TEXT("Mansfield"),TEXT("Marcy"),TEXT("Catskills"),TEXT("Buffalo")};
 const double Starts[][4]={{42.3519,-71.01138,42.38,-71.0},{42.60,-73.22,42.6376,-73.1661},{44.225,-71.36,44.2706,-71.3033},{44.50,-72.88,44.5438,-72.8143},{44.07,-73.99,44.1127,-73.9237},{41.95,-74.45,41.998,-74.385},{42.8864,-78.8784,42.9,-78.80}};
 double ResetE=34,ResetN=-706,StartHeading=19.68;FString RequestedRegion;if(FParse::Value(FCommandLine::Get(),TEXT("FlightlineStartRegion="),RequestedRegion))for(int32 I=0;I<7;++I)if(RequestedRegion.Equals(RegionNames[I],ESearchCase::IgnoreCase))RegionalStartIndex=I;
 if(Ground)RegionalStartIndex=0;if(RegionalTerrain&&RegionalTerrain->IsReady()&&RegionalStartIndex>0){FVector2D P;if(FlightlineGeo::Project(Starts[RegionalStartIndex][0],Starts[RegionalStartIndex][1],P)){ResetE=P.X;ResetN=P.Y;double D,Bearing;if(FlightlineGeo::Inverse(Starts[RegionalStartIndex][0],Starts[RegionalStartIndex][1],Starts[RegionalStartIndex][2],Starts[RegionalStartIndex][3],D,Bearing))StartHeading=FMath::RadiansToDegrees(Bearing);}float Existing;if(!TerrainScenery->TryRenderedHeight(ResetE,ResetN,Existing))TerrainScenery->PrimeAt(ResetE,ResetN);}
 if(!CityCommandRead){CityCommandRead=true;FString RequestedCity;UFlightlineCityScenery::FCity City;if(CityScenery&&FParse::Value(FCommandLine::Get(),TEXT("FlightlineStartCity="),RequestedCity)&&CityScenery->FindCity(RequestedCity,City))CityStartId=City.Id;}
 if(Ground)CityStartId=0;
 if(CityStartId&&CityScenery){UFlightlineCityScenery::FCity City;if(CityScenery->FindCity(CityStartId,City)){ResetE=City.E-3500;ResetN=City.N-2500;double Lat,Lon,TargetLat,TargetLon,Distance,Bearing;if(FlightlineGeo::Unproject(ResetE,ResetN,Lat,Lon)&&FlightlineGeo::Unproject(City.E,City.N,TargetLat,TargetLon)&&FlightlineGeo::Inverse(Lat,Lon,TargetLat,TargetLon,Distance,Bearing))StartHeading=FMath::RadiansToDegrees(Bearing);TerrainScenery->PrimeAt(ResetE,ResetN);}}
 PendingReset->SetNumberField(TEXT("x"),ResetE);PendingReset->SetNumberField(TEXT("z"),-ResetN);
 float GroundHeight=0;TerrainScenery->TryRenderedHeight(ResetE,ResetN,GroundHeight);
 if(GEngine&&RegionalTerrain&&RegionalTerrain->IsReady()){FString Place=RegionNames[RegionalStartIndex];UFlightlineCityScenery::FCity City;if(CityStartId&&CityScenery&&CityScenery->FindCity(CityStartId,City))Place=City.Name;GEngine->AddOnScreenDebugMessage(172,12,FColor::Green,FString::Printf(TEXT("%s | F3 cities | F7 terrain region | P fly"),*Place));}
 Gear=Ground?1.f:0.f;SpeedBrake=0;
 const float ResetAltitude=Ground?GroundHeight+1.6f:FMath::Max(1524.f,GroundHeight+1000.f);
 SetActorLocation(FVector(ResetN*100,ResetE*100,ResetAltitude*100));
 PendingReset->SetNumberField(TEXT("y"),ResetAltitude);
 PendingReset->SetNumberField(TEXT("heading"),StartHeading); PendingReset->SetNumberField(TEXT("ias"),300);
 PendingReset->SetNumberField(TEXT("gear"),Gear);PendingReset->SetNumberField(TEXT("speedbrake"),SpeedBrake);
 WriteWeather(PendingReset.ToSharedRef());
 PendingReset->SetNumberField(TEXT("terrain_elevation_m"),GroundHeight);
 PendingReset->SetBoolField(TEXT("paused"),true); CenterHead();
}
void AFlightlinePawn::ResetAirborne(){ResetAircraft(false);}
void AFlightlinePawn::ResetRunway(){ResetAircraft(true);}
void AFlightlinePawn::Pause(){
 if(IsMenuOpen()||(VR.bRequested&&!VR.bReady))return;
 if(bReady){bPaused=!bPaused;if(bPaused)bGunTriggerBlocked=true;return;}
 if(CanRetryDynamics()&&GetWorld()->GetGameViewport()){
  const bool Combat=Dogfight&&Dogfight->IsActive();
  StopDynamics(true);StartDynamics();ResetAirborne();if(Combat)Dogfight->Arm();
 }
}
void AFlightlinePawn::ToggleMouseCapture(){
 bLooking=false;bPaused=true;bGunTriggerBlocked=true;Elevator=Aileron=Rudder=0;SetMouseReleased(true);
}
void AFlightlinePawn::SetMouseReleased(bool Released){
 bMouseReleased=Released;
 if(auto* PC=Cast<APlayerController>(GetController())){
  PC->bShowMouseCursor=bMouseReleased;
  if(bMouseReleased){FInputModeGameAndUI Mode;Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);Mode.SetHideCursorDuringCapture(false);PC->SetInputMode(Mode);}
  else {FInputModeGameOnly Mode;PC->SetInputMode(Mode);}
  if(auto* Viewport=GetWorld()->GetGameViewport()){Viewport->SetMouseCaptureMode(bMouseReleased?EMouseCaptureMode::NoCapture:EMouseCaptureMode::CapturePermanently_IncludingInitialMouseDown);Viewport->SetMouseLockMode(bMouseReleased?EMouseLockMode::DoNotLock:EMouseLockMode::LockOnCapture);}
 }
}
void AFlightlinePawn::ExitGame(){UKismetSystemLibrary::QuitGame(this,Cast<APlayerController>(GetController()),EQuitPreference::Quit,false);}
void AFlightlinePawn::AdjustZoom(float Degrees){if(VR.bRequested)return;if(FMath::IsFinite(Degrees))Camera->SetFieldOfView(FMath::Clamp(Camera->FieldOfView+Degrees,40.f,105.f));}
void AFlightlinePawn::ToggleFreeLook(){if(bLooking)LookOff();else LookOn();}
void AFlightlinePawn::LookOn(){if(IsMenuOpen()||VR.bRequested)return;bLooking=true;SetMouseReleased(false);}
void AFlightlinePawn::LookOff(){bLooking=false;SetMouseReleased(true);}
void AFlightlinePawn::CenterHead(){if(VR.bRequested){RecenterVR();return;}TargetHeadYaw=0;TargetHeadPitch=-10;TargetLean=FVector::ZeroVector;Camera->SetFieldOfView(85);}
void AFlightlinePawn::SetHeadLean(const FVector& Value){if(VR.bRequested||Value.ContainsNaN())return;TargetLean=FVector(FMath::Clamp(Value.X,-18.,18.),FMath::Clamp(Value.Y,-22.,22.),FMath::Clamp(Value.Z,-12.,12.));}
void AFlightlinePawn::AdjustFlaps(int Direction,bool Wrap){if(IsMenuOpen())return;int Detent=FMath::RoundToInt(Flaps*4)+(Direction<0?-1:1);Detent=Wrap?(Detent+5)%5:FMath::Clamp(Detent,0,4);Flaps=Detent*.25f;bManualFlaps=true;}
void AFlightlinePawn::CycleFlaps(){AdjustFlaps(1,true);}
void AFlightlinePawn::RetractFlapsKey(){AdjustFlaps(-1);}
void AFlightlinePawn::SetupPlayerInputComponent(UInputComponent* Input) {
 Super::SetupPlayerInputComponent(Input);
 Input->BindKey(EKeys::F10,IE_Pressed,this,&AFlightlinePawn::ToggleVR);
 Input->BindKey(EKeys::SpaceBar,IE_Pressed,this,&AFlightlinePawn::VRRecenterKey);
 Input->BindKey(EKeys::Enter,IE_Pressed,this,&AFlightlinePawn::SelectVRMenu);
 Input->BindKey(EKeys::Up,IE_Pressed,this,&AFlightlinePawn::VRUp);
 Input->BindKey(EKeys::Down,IE_Pressed,this,&AFlightlinePawn::VRDown);
 Input->BindKey(EKeys::Left,IE_Pressed,this,&AFlightlinePawn::VRLeft);
 Input->BindKey(EKeys::Right,IE_Pressed,this,&AFlightlinePawn::VRRight);
 Input->BindKey(EKeys::F4,IE_Pressed,this,&AFlightlinePawn::ToggleAirportLocators);
 Input->BindKey(EKeys::F3,IE_Pressed,this,&AFlightlinePawn::OpenCityMenu);
 Input->BindKey(EKeys::F2,IE_Pressed,this,&AFlightlinePawn::ToggleMissionMenu);
 Input->BindKey(EKeys::F5,IE_Pressed,this,&AFlightlinePawn::StartDogfight);
 Input->BindKey(EKeys::F6,IE_Pressed,this,&AFlightlinePawn::StopDogfight);
 Input->BindKey(EKeys::N,IE_Pressed,this,&AFlightlinePawn::CycleRouteDestination);
 Input->BindKey(EKeys::H,IE_Pressed,this,&AFlightlinePawn::ToggleRouteGuides);
 Input->BindKey(EKeys::F8,IE_Pressed,this,&AFlightlinePawn::ToggleLandmarks);
 Input->BindKey(EKeys::F7,IE_Pressed,this,&AFlightlinePawn::NextRegionalStart);
 Input->BindKey(EKeys::Tab,IE_Pressed,this,&AFlightlinePawn::LockDogfightTarget);
 Input->BindKey(EKeys::G,IE_Pressed,this,&AFlightlinePawn::ToggleGear);
 Input->BindKey(EKeys::B,IE_Pressed,this,&AFlightlinePawn::ToggleSpeedBrake);
 Input->BindKey(EKeys::P,IE_Pressed,this,&AFlightlinePawn::KeyboardPause);
 Input->BindKey(EKeys::V,IE_Pressed,this,&AFlightlinePawn::ToggleWeatherMenu);
 Input->BindKey(EKeys::Escape,IE_Pressed,this,&AFlightlinePawn::EscapeOrPause);
 Input->BindKey(EKeys::F1,IE_Pressed,this,&AFlightlinePawn::ToggleCredits);
 Input->BindKey(EKeys::R,IE_Pressed,this,&AFlightlinePawn::ResetAirborne);
 Input->BindKey(EKeys::T,IE_Pressed,this,&AFlightlinePawn::ResetRunway);
 Input->BindKey(EKeys::C,IE_Pressed,this,&AFlightlinePawn::CenterHead);
 Input->BindKey(EKeys::Home,IE_Pressed,this,&AFlightlinePawn::CenterHead);
 Input->BindKey(EKeys::F,IE_Pressed,this,&AFlightlinePawn::CycleFlaps);
 Input->BindKey(FInputChord(EKeys::F,true,false,false,false),IE_Pressed,this,&AFlightlinePawn::RetractFlapsKey);
 Input->BindKey(EKeys::F9,IE_Pressed,this,&AFlightlinePawn::CalibrateJoystickCenter);
 Input->BindKey(EKeys::M,IE_Pressed,this,&AFlightlinePawn::ToggleFreeLook);
 Input->BindKey(EKeys::RightMouseButton,IE_Pressed,this,&AFlightlinePawn::LookOn);
 Input->BindKey(EKeys::RightMouseButton,IE_Released,this,&AFlightlinePawn::LookOff);
}
void AFlightlinePawn::ApplyTelemetry(const TSharedPtr<FJsonObject>& M) {
 double Id=0; if(!M->TryGetNumberField(TEXT("last_reset_id"),Id)||int32(Id)!=ResetID)return;
 const TCHAR* Required[]={TEXT("x"),TEXT("y"),TEXT("z"),TEXT("pitch"),TEXT("yaw"),TEXT("roll"),TEXT("ias"),TEXT("trim"),TEXT("throttle"),TEXT("vertical_speed"),TEXT("rpm"),TEXT("fuel_gal"),TEXT("flap_degrees")};
 for(auto K:Required){double V=0;if(!M->TryGetNumberField(K,V)||!FMath::IsFinite(V)){bReady=false;bPaused=true;DynamicsStatus=TEXT("Invalid dynamics telemetry; aircraft frozen");return;}}
 FString Error;M->TryGetStringField(TEXT("error"),Error);if(!Error.IsEmpty()){bReady=false;bPaused=true;DynamicsStatus=Error;return;}
 if(PendingReset.IsValid()){Throttle=M->GetNumberField(TEXT("throttle"));Trim=M->GetNumberField(TEXT("trim"));PendingReset.Reset();}
 bReady=true;Age=0;DynamicsStatus=TEXT("JSBSim F-16 approximation / free flight");
 // JSBSim bridge: east/up/south metres, pitch-up, negative heading/roll radians.
 if(!bGraphicsFixture)SetActorLocation(FVector(-M->GetNumberField(TEXT("z")),M->GetNumberField(TEXT("x")),M->GetNumberField(TEXT("y")))*100);
 PitchDegrees=FMath::RadiansToDegrees(M->GetNumberField(TEXT("pitch")));
 HeadingDegrees=FMath::RadiansToDegrees(-M->GetNumberField(TEXT("yaw")));
 RollDegrees=FMath::RadiansToDegrees(-M->GetNumberField(TEXT("roll")));
 double GridHeading=HeadingDegrees;if(RegionalTerrain&&RegionalTerrain->IsReady()){double G;if(M->TryGetNumberField(TEXT("grid_heading_deg"),G)&&FMath::IsFinite(G))GridHeading=G;}if(!bGraphicsFixture)SetActorRotation(FRotator(PitchDegrees,GridHeading,RollDegrees));
 AirspeedMPH=M->GetNumberField(TEXT("ias"))*1.150779;AltitudeFeet=M->GetNumberField(TEXT("y"))*3.28084;
 VerticalSpeedFPM=M->GetNumberField(TEXT("vertical_speed"))*196.8504;EngineRPM=M->GetNumberField(TEXT("rpm"));
 auto Number=[&](const TCHAR* Key,double Default){double V=Default;if(!M->TryGetNumberField(Key,V)||!FMath::IsFinite(V))return Default;return V;};
 MeasuredRollRate=Number(TEXT("p"),0);
 SolverVelocity=FVector(Number(TEXT("velocity_world_north_mps"),Number(TEXT("velocity_north_mps"),0)),Number(TEXT("velocity_world_east_mps"),Number(TEXT("velocity_east_mps"),0)),Number(TEXT("vertical_speed"),0))*100;
 SolverWind=FVector(Number(TEXT("total_wind_north_mps"),0),Number(TEXT("total_wind_east_mps"),0),-Number(TEXT("total_wind_down_mps"),0))*100;
 SolverDensity=FMath::Clamp(Number(TEXT("density_kg_m3"),1.225),.1,1.8);
 FlightlineEnemyF16::AnimatePilotControls(FlightControlSurfaces,Number(TEXT("left_aileron_deg"),0),Number(TEXT("right_aileron_deg"),0),Number(TEXT("elevator_deg"),0));
 double T=0; if(M->TryGetNumberField(TEXT("time"),T)&&FMath::IsFinite(T))SolverTime=T;
 FuelGallons=M->GetNumberField(TEXT("fuel_gal"));FlapDegrees=M->GetNumberField(TEXT("flap_degrees"));
 double Mach=0,GLoad=1,FuelLb=0,GearPos=0,BrakePos=0;
 M->TryGetNumberField(TEXT("mach"),Mach);M->TryGetNumberField(TEXT("g_load"),GLoad);M->TryGetNumberField(TEXT("fuel_lb"),FuelLb);M->TryGetNumberField(TEXT("gear_position"),GearPos);M->TryGetNumberField(TEXT("speedbrake_position"),BrakePos);
 if(Cockpit&&FMath::IsFinite(Mach)&&FMath::IsFinite(GLoad)&&FMath::IsFinite(FuelLb)&&FMath::IsFinite(GearPos)&&FMath::IsFinite(BrakePos))Cockpit->UpdateJet(Mach,GLoad,FuelLb,GearPos,BrakePos);
}
void AFlightlinePawn::Tick(float Dt) {
 Super::Tick(Dt);FlightlineCloud::Tick(GetActorLocation(),SolverVelocity);if(FlightlineCloud::Enabled()&&GEngine)GEngine->AddOnScreenDebugMessage(176,0,FColor::Cyan,FlightlineCloud::Status());Age+=Dt;SendAge+=Dt;
 if(Socket){TArray<uint8> LatestTelemetry;uint32 Size=0;int32 Drained=0;while(Drained++<64&&Socket->HasPendingData(Size)){
  if(Size>16384){TArray<uint8> Skip;Skip.SetNumUninitialized(FMath::Min(Size,65507u));int32 N=0;Socket->Recv(Skip.GetData(),Skip.Num(),N);continue;}
  TArray<uint8> Data;Data.SetNumUninitialized(Size+1);int32 Count=0;
  auto Sender=ISocketSubsystem::Get(PLATFORM_SOCKETSUBSYSTEM)->CreateInternetAddr();
  if(!Socket->RecvFrom(Data.GetData(),Size,Count,*Sender))break;
  if(!Destination.IsValid()||Sender->GetPort()!=Destination->GetPort()||Sender->ToString(false)!=TEXT("127.0.0.1"))continue;
  Data[Count]=0;LatestTelemetry=MoveTemp(Data);
 }
 // Physics stays at 120Hz; consume the newest sender-validated state once per render frame.
 if(!LatestTelemetry.IsEmpty()){FString Text=UTF8_TO_TCHAR(reinterpret_cast<const char*>(LatestTelemetry.GetData()));TSharedPtr<FJsonObject> M;
  if(FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text),M)&&M.IsValid())ApplyTelemetry(M);
 }}
 TickVR(Dt);
 auto* PC=Cast<APlayerController>(GetController());
 if(PC){
  const bool Focus=bLiveFlightBenchmark||bDogfightValidation||bJoystickValidation||(VR.bRequested?VR.bReady:FPlatformApplicationMisc::IsThisApplicationForeground());
  if(bJoystickValidation&&FParse::Param(FCommandLine::Get(),TEXT("FlightlineInputOwnershipQA"))){const FKey Keys[]={EKeys::Right,EKeys::Left,EKeys::Z,EKeys::X,EKeys::Down};for(int I=0;I<5;++I){const bool Held=JoystickValidationAge>=2+I*2&&JoystickValidationAge<4+I*2;PC->InputKey(FInputKeyParams(Keys[I],Held?IE_Pressed:IE_Released,Held?1.:0.));}}
  if(!Focus){bPaused=true;bLooking=false;if(!bMouseReleased)SetMouseReleased(true);}
  auto Axis=[PC](FKey Positive,FKey Negative){return float(PC->IsInputKeyDown(Positive))-float(PC->IsInputKeyDown(Negative));};
  const float Step=FMath::Min(Dt,.05f);
  if(Joystick&&!bDogfightValidation)ApplyJoystickSample(Joystick->GetSample(),Step,Focus,PC);
  auto Control=[&](float Current,FKey Positive,FKey Negative,float Stick){const bool Active=Focus&&!IsMenuOpen();const float Target=FFlightlineJoystickMapping::PrimaryAxis(bJoystickConnected,Active,Stick,Axis(Positive,Negative));return !Active||bJoystickConnected?Target:FMath::FInterpConstantTo(Current,Target,Step,2);};
  Elevator=Control(Elevator,EKeys::Down,EKeys::Up,JoystickAxes.Y);
  Aileron=Control(Aileron,EKeys::Right,EKeys::Left,JoystickAxes.X);
  Rudder=Control(Rudder,EKeys::X,EKeys::Z,JoystickAxes.Z);
  // Explicit unattended graphics fixture only; normal joystick ownership stays above.
  if(bAutomationPilot){Aileron=Elevator=Rudder=0;}
  if(Focus&&!bPaused){Throttle=FMath::Clamp(Throttle+Axis(EKeys::W,EKeys::S)*Step*.25f,0.f,1.f);Trim=FMath::Clamp(Trim+Axis(EKeys::RightBracket,EKeys::LeftBracket)*Step*.2f,-1.f,1.f);
  }
  if(Focus&&!IsMenuOpen()&&!VR.bRequested){
   AdjustZoom(Axis(EKeys::A,EKeys::Q)*Step*25);
   if(bLooking){float X,Y;PC->GetInputMouseDelta(X,Y);TargetHeadYaw+=X*.15f;TargetHeadPitch-=Y*.15f;}
   TargetHeadYaw+=FMath::Clamp(Axis(EKeys::L,EKeys::J)+Axis(EKeys::NumPadSix,EKeys::NumPadFour),-1.f,1.f)*Step*90;TargetHeadPitch+=FMath::Clamp(Axis(EKeys::I,EKeys::K)+Axis(EKeys::NumPadEight,EKeys::NumPadTwo),-1.f,1.f)*Step*60;
   const float Wheel=PC->GetInputAnalogKeyState(EKeys::MouseWheelAxis);
   if(PC->IsInputKeyDown(EKeys::LeftShift)||PC->IsInputKeyDown(EKeys::RightShift))SetHeadLean(TargetLean+FVector(Wheel*2.5,0,0));
   else AdjustZoom(-Wheel*4);
   SetHeadLean(TargetLean+FVector(0,0,Axis(EKeys::PageUp,EKeys::PageDown)*Step*20));
  }
  TargetHeadYaw=FMath::Clamp(TargetHeadYaw,-165.f,165.f);TargetHeadPitch=FMath::Clamp(TargetHeadPitch,-75.f,85.f);
  const FQuat Goal=FRotator(TargetHeadPitch,TargetHeadYaw,0).Quaternion();
  if(!bGraphicsFixture&&!VR.bRequested)HeadMount->SetRelativeLocation(FMath::Lerp(HeadMount->GetRelativeLocation(),FVector(-10,-23,75)+TargetLean,1-FMath::Exp(-14*Step)));
  if(!bGraphicsFixture&&!VR.bRequested)HeadMount->SetRelativeRotation(FQuat::Slerp(HeadMount->GetRelativeRotation().Quaternion(),Goal,1-FMath::Exp(-14*Step)).GetNormalized());
 }
 if(Backend.IsValid()&&Age>3){bReady=false;bPaused=true;DynamicsStatus=TEXT("Flight solver is not responding");}
 if(Backend.IsValid()&&!FPlatformProcess::IsProcRunning(Backend)){bReady=false;bPaused=true;DynamicsStatus=TEXT("Flight solver exited");}
 if(bDogfightValidation&&bReady&&DogfightValidationAge>=8)bPaused=false;
 if(bDogfightValidation)DriveDogfightTestPilot(Dt);
 const bool InCombat=Dogfight&&Dogfight->IsActive();
 if(InCombat){
  const auto& Round=Dogfight->State();
  const FVector GroundProbe=Round.Phase==FFlightlineDuel::EPhase::Engaged?Round.Enemy:GetActorLocation();
  float Ground=0;TerrainScenery->TryRenderedHeight(GroundProbe.Y/100,GroundProbe.X/100,Ground);
  const bool Fire=FilterGunTrigger((PC&&(PC->IsInputKeyDown(EKeys::LeftControl)||PC->IsInputKeyDown(EKeys::RightControl)))||bJoystickBrakes);
  const int32 ShotsBefore=Dogfight->State().PlayerShots;
  Dogfight->Update(Dt,bReady,bPaused||IsMenuOpen(),Fire,FMath::Max(15000.,Ground*100.+12000.),SolverVelocity,SolverWind,SolverDensity);
  if(AircraftAudio&&Dogfight->State().PlayerShots>ShotsBefore)AircraftAudio->PlayGunPulse();
 }
 RoadTraffic->SetPaused(bPaused||!bReady);
 if(!FParse::Param(FCommandLine::Get(),TEXT("FlightlineWeatherValidation"))&&!FParse::Param(FCommandLine::Get(),TEXT("FlightlineCloudBenchmark")))WeatherEffects->SetConditions(RainLevel,SnowLevel,VisibilityKm,CloudLevel,WindFromDegrees,WindSpeedKts);
 if(SendAge> (PendingReset.IsValid()?.2f:1.f/120)){
  SendAge=0;if(PendingReset.IsValid())Send(PendingReset.ToSharedRef());else{
   auto C=MakeShared<FJsonObject>();C->SetNumberField(TEXT("elevator"),Elevator);C->SetNumberField(TEXT("aileron"),Aileron);C->SetNumberField(TEXT("rudder"),Rudder);
   C->SetNumberField(TEXT("throttle"),Throttle);C->SetNumberField(TEXT("trim"),Trim);C->SetNumberField(TEXT("flaps"),Flaps);C->SetBoolField(TEXT("flaps_manual"),bManualFlaps);
   C->SetNumberField(TEXT("gear"),Gear);C->SetNumberField(TEXT("speedbrake"),SpeedBrake);
   WriteWeather(C);
   C->SetNumberField(TEXT("brake"),((bJoystickBrakes&&!InCombat)||(!VR.bRequested&&PC&&PC->IsInputKeyDown(EKeys::SpaceBar)))?1:0);C->SetBoolField(TEXT("paused"),bPaused||!bReady);Send(C);
  }
 }
 if(Cockpit){Cockpit->UpdateRadar(InCombat,InCombat&&Dogfight->HasRadarBlip(),InCombat&&Dogfight->IsLocked(),InCombat?Dogfight->Azimuth():0,InCombat?Dogfight->RangeKm():0,InCombat&&Dogfight->HasRadarBlip()?Dogfight->ScopeKm():5);Cockpit->Update(AirspeedMPH,AltitudeFeet,VerticalSpeedFPM,EngineRPM,FuelGallons,FlapDegrees,Trim,PitchDegrees,RollDegrees,HeadingDegrees,Elevator,Aileron,SolverTime);}
 if(GEngine)GEngine->AddOnScreenDebugMessage(171,0,bJoystickConnected?FColor::Green:FColor::Silver,JoystickStatus);
 if(bJoystickValidation)TickJoystickValidation(Dt);
 if(bDogfightValidation)TickDogfightValidation(Dt);
 if(bEnemyShowcase)TickEnemyShowcase(Dt);

 if(GEngine)GEngine->AddOnScreenDebugMessage(170,0,FColor::White,FString::Printf(TEXT("FIGHTER / NORTHEAST | %s | %.0f KIAS | %.0f ft | N2 %.0f%% | TEF %.0f deg (%s %.0f%%)\nP pause | Esc free cursor | W/S power | G gear | B speedbrake | F flaps | Shift+F retract | Space brakes\nM mouse look | I/J/K/L look | Q/A zoom | C recenter | V weather | F3 towns/airports | F4 airport locators | F7 terrain region | R air reset | T runway\n%s"),bPaused?TEXT("PAUSED"):TEXT("FLYING"),AirspeedMPH/1.150779f,AltitudeFeet,EngineRPM/100,FlapDegrees,bManualFlaps?TEXT("MAN"):TEXT("AUTO"),Flaps*100,*DynamicsStatus));
}
void AFlightlinePawn::EndPlay(const EEndPlayReason::Type Reason){
 StopDogfight();
 ApplyVRQuality(false);
 if(VRLayer)VRLayer->DestroyComponent();if(VRMarkers)VRMarkers->DestroyComponent();
 if(bSessionAutoSave)SaveSession();
 if(MissionWidget.IsValid())if(auto* Viewport=GetWorld()->GetGameViewport())Viewport->RemoveViewportWidgetContent(MissionWidget.ToSharedRef());
 MissionWidget.Reset();
 if(WeatherMenuWidget.IsValid())if(auto* Viewport=GetWorld()->GetGameViewport())Viewport->RemoveViewportWidgetContent(WeatherMenuWidget.ToSharedRef());
 if(ExitWidget.IsValid())if(auto* Viewport=GetWorld()->GetGameViewport())Viewport->RemoveViewportWidgetContent(ExitWidget.ToSharedRef());
 if(CreditsWidget.IsValid())if(auto* Viewport=GetWorld()->GetGameViewport())Viewport->RemoveViewportWidgetContent(CreditsWidget.ToSharedRef());
 ExitWidget.Reset();WeatherMenuWidget.Reset();CreditsWidget.Reset();
 auto Shutdown=MakeShared<FJsonObject>();Shutdown->SetStringField(TEXT("action"),TEXT("shutdown"));Send(Shutdown);
 StopDynamics(false);FlightlineCloud::Shutdown();Super::EndPlay(Reason);
}













void AFlightlinePawn::ToggleAirportLocators(){if(Airports)Airports->ToggleLocators();}
