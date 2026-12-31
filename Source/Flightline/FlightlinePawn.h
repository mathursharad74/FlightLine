#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "HAL/PlatformProcess.h"
#include "FlightlineSessionSettings.h"
#include "FlightlineVR.h"
#include "FlightlinePawn.generated.h"
class UFlightlineCockpit;
class UFlightlineRoadTraffic;
class UFlightlineRoadSurface;
class UFlightlineAircraftAudio;
class UFlightlineWeather;
class UFlightlineRunwayLights;
class UFlightlineAirports;
class UFlightlineTerrainElevation;
class UFlightlineTerrainScenery;
class UFlightlineRegionalTerrain;
class UFlightlineLandmarks;
class UFlightlineRouteGuides;
class UFlightlineCityScenery;
class UFlightlineVegetation;
class UFlightlineJoystick;
class UFlightlineDogfight;
struct FFlightlineJoystickSample;
class APlayerController;
class FSocket;
class FInternetAddr;
class UCameraComponent;
class ACameraActor;
class USceneComponent;
class FJsonObject;
class SWidget;
template<typename OptionType> class SComboBox;
class UCanvasRenderTarget2D;
class UCanvas;
class ULineBatchComponent;
struct FFlightlineCityChoice {int32 Id=0;FString Label,Search;};
UCLASS()
class FLIGHTLINE_API AFlightlinePawn : public APawn {
 GENERATED_BODY()
public:
 AFlightlinePawn();
 void SetHeadLean(const FVector& Value);
 virtual void BeginPlay() override;
 virtual void Tick(float DeltaSeconds) override;
 virtual void EndPlay(const EEndPlayReason::Type Reason) override;
 virtual void SetupPlayerInputComponent(UInputComponent* Input) override;
 UPROPERTY(VisibleAnywhere, BlueprintReadOnly) UCameraComponent* Camera;
 UPROPERTY(VisibleAnywhere) USceneComponent* HeadMount;
 UPROPERTY(BlueprintReadOnly) float AirspeedMPH=0;
 UPROPERTY(BlueprintReadOnly) float AltitudeFeet=0;
 UPROPERTY(BlueprintReadOnly) float VerticalSpeedFPM=0;
 UPROPERTY(BlueprintReadOnly) float EngineRPM=0;
 UPROPERTY(BlueprintReadOnly) float FuelGallons=0;
 UPROPERTY(BlueprintReadOnly) float FlapDegrees=0;
 UPROPERTY(BlueprintReadOnly) float PitchDegrees=0;
 UPROPERTY(BlueprintReadOnly) float RollDegrees=0;
 UPROPERTY(BlueprintReadOnly) float HeadingDegrees=0;
 UPROPERTY(BlueprintReadOnly) FString DynamicsStatus;
 UPROPERTY(BlueprintReadOnly) bool bPaused=true;
 bool IsVRActive() const{return VR.bActive;}
 bool IsVRRequested() const{return VR.bRequested;}
private:
 void InitializeSceneLighting();
 void InitializeDesktopPacing();
 UPROPERTY() class UFlightlineMiniMap* MiniMap=nullptr;
 friend class FFlightlineTownSearch;
 UPROPERTY() TArray<USceneComponent*> FlightControlSurfaces;
 FFlightlineVRState VR;
 friend class FFlightlineVRPawnAutomation;
 UPROPERTY(Transient) UFlightlineVRLayer* VRLayer=nullptr;
 UPROPERTY(Transient) UCanvasRenderTarget2D* VRPanel=nullptr;
 UPROPERTY(Transient) ULineBatchComponent* VRMarkers=nullptr;
 FString VRStatus,VRHeadsetName;
 bool bVRMenuOpen=false,bVRRecenterPending=false;
 bool bVRPauseKeyDown=false,bVRCenterKeyDown=false;
 bool ShouldShowVRPanel() const{return VR.bActive&&(bVRMenuOpen||bPaused);}
 int32 VRSelection=0,VRPreviousPOV=-1;
 float VRPanelAge=0,VRSeatHeight=0,VRDesktopFOV=85;
 int32 VRGraphicsTier=0;
 TArray<double> VRWallFrames,VRGPUFrames,VRGameFrames,VRRenderFrames,VRRHIFrames;
 double VRLastFrameStamp=0,VRReadySince=0;
 bool bVRQualityApplied=false;
 bool bVRHeadSeeded=false;
 FVector VRFirstHead=FVector::ZeroVector;
 FQuat VRFirstOrientation=FQuat::Identity;
 double VRMaxHeadTravel=0,VRMaxHeadTurn=0;
 int32 VRTrackedFrames=0,VRStereoFrames=0;
 void InitializeVR();
 void ToggleVR();
 void DisableVR();
 void TickVR(float Dt);
 void RecenterVR();
 void ToggleVRMenu();
 void NavigateVRMenu(int32 Direction);
 void VRUp(){NavigateVRMenu(-1);}
 void VRDown(){NavigateVRMenu(1);}
 void VRLeft(){AdjustVRMenu(-1);}
 void VRRight(){AdjustVRMenu(1);}
 void VRRecenterKey(){if(VR.bRequested)RecenterVR();}
 void AdjustVRMenu(int32 Direction);
 void SelectVRMenu();
 void ApplyVRQuality(bool Enable);
 UFUNCTION() void DrawVRPanel(UCanvas* Canvas,int32 Width,int32 Height);
 UPROPERTY() UFlightlineCockpit* Cockpit;
 UPROPERTY() UFlightlineRoadTraffic* RoadTraffic;
 UPROPERTY() UFlightlineRoadSurface* RoadSurface;
 UPROPERTY() UFlightlineAircraftAudio* AircraftAudio;
 UPROPERTY() UFlightlineWeather* WeatherEffects;
 UPROPERTY() UFlightlineRunwayLights* RunwayLights;
 UPROPERTY() UFlightlineAirports* Airports=nullptr;
 void ToggleAirportLocators();
 UPROPERTY() UFlightlineTerrainElevation* TerrainElevation;
 UPROPERTY() UFlightlineRegionalTerrain* RegionalTerrain=nullptr;
 UPROPERTY() UFlightlineTerrainScenery* TerrainScenery;
 UPROPERTY() UFlightlineVegetation* Vegetation;
 UPROPERTY() UFlightlineJoystick* Joystick;
 UPROPERTY() UFlightlineDogfight* Dogfight;
 bool bDogfightValidation=false;
 bool bEnemyShowcase=false;
 float EnemyShowcaseAge=0;
 UPROPERTY(Transient) ACameraActor* EnemyShowcaseCamera=nullptr;
 void TickEnemyShowcase(float Dt);
 float DogfightValidationAge=0;
 FVector SolverVelocity=FVector::ZeroVector,SolverWind=FVector::ZeroVector;
 double SolverDensity=1.225;
 bool bDogfightSawSearch=false,bDogfightSawLock=false,bDogfightTestFired=false;
 float DogfightMinAimError=180,DogfightMaxRoll=0,DogfightTriggerSeconds=0;
 void StartDogfight();
 void StopDogfight();
 void LockDogfightTarget();
 bool DriveDogfightTestPilot(float Dt);
 void TickDogfightValidation(float Dt);
 friend class FFlightlineJoystickControlAutomation;
 bool bJoystickConnected=false,bJoystickThrottleArmed=false,bJoystickThrottleSeeded=false,bJoystickBrakes=false;
 uint32 JoystickPreviousButtons=0;
 float JoystickInitialThrottle=0;
 FString JoystickIdentity;
 FVector JoystickAxes=FVector::ZeroVector;
 FString JoystickStatus;
 bool bJoystickValidation=false;
 float JoystickValidationAge=0;
 TArray<TSharedPtr<FJsonValue>> InputOwnershipTrace;
 int32 KeyboardInterferenceSamples=0;
 float MaximumAxisOwnershipError=0;
 float MeasuredRollRate=0;
 int32 JoystickValidationSamples=0,JoystickValidationConnected=0;
 uint32 JoystickValidationButtons=0;
 double JoystickValidationMaxPollMs=0;
 FVector4 JoystickValidationMin{1,1,1,1},JoystickValidationMax{-1,-1,-1,-1};
 void TickJoystickValidation(float Dt);
 void ApplyJoystickSample(const FFlightlineJoystickSample& Sample,float Step,bool Focus,APlayerController* PC);
 void CalibrateJoystickCenter();
 float SolverTime=0;
 friend class FFlightlinePawnAutomation;
 friend class UFlightlineValidationDriver;
 friend class FFlightlineGearFlapAutomation;
 friend class UFlightlineWaterAppearance;
 bool bLiveFlightBenchmark=false;
 bool bAutomationPilot=false;
 FSocket* Socket=nullptr;
 TSharedPtr<FInternetAddr> Destination;
 FProcHandle Backend;
 TSharedPtr<FJsonObject> PendingReset;
 int32 ResetID=0;
 bool bReady=false, bLooking=false, bGraphicsFixture=false, bMouseReleased=true;
 TSharedPtr<SWidget> ExitWidget;
 TSharedPtr<SWidget> WeatherMenuWidget;
 bool bWeatherMenuOpen=false;
 bool bCreditsOpen=false;
 TSharedPtr<SWidget> CreditsWidget;
 TSharedPtr<SWidget> MissionWidget;
 bool bMissionOpen=false,bPersistSession=false,bSessionAutoSave=true;
 bool bGunTriggerBlocked=true;
 bool FilterGunTrigger(bool Held){if(bPaused||!bReady||IsMenuOpen()){bGunTriggerBlocked=true;return false;}if(!Held)bGunTriggerBlocked=false;return Held&&!bGunTriggerBlocked;}
 friend class FFlightlineMissionAutomation;
 FString SelectedMission=TEXT("dogfight"),SessionStatus;
 FFlightlineSessionSettings CaptureSession() const;
 void ApplySession(const FFlightlineSessionSettings& Settings);
 void SaveSession();
 void LoadSession();
 void InstallMissionMenu();
 void ToggleMissionMenu();
 void PrepareMission();
 void SetWeatherPreset(int32 Kind);
 bool IsMenuOpen() const{return bWeatherMenuOpen||bCreditsOpen||bMissionOpen||bVRMenuOpen;}
 void InstallCredits();
 void ToggleCredits();
 void EscapeOrPause(){if(VR.bRequested)ToggleVRMenu();else if(bMissionOpen)ToggleMissionMenu();else if(bWeatherMenuOpen)ToggleWeatherMenu();else if(bCreditsOpen)ToggleCredits();else ToggleMouseCapture();}
 float WindSpeedKts=0,WindFromDegrees=0,GustKts=0,TurbulenceLevel=0;
 float TemperatureC=15,PressureHpa=1013.25f,RainLevel=0,SnowLevel=0,CloudLevel=.15f,VisibilityKm=30;
 void InstallWeatherMenu();
 void ToggleWeatherMenu();
 void WriteWeather(const TSharedRef<FJsonObject>& Message);
 float Age=0, SendAge=0, Throttle=0.65f, Trim=0, Flaps=0, Elevator=0, Aileron=0, Rudder=0;
 bool bManualFlaps=false;
 float Gear=0,SpeedBrake=0;
 void ToggleGear(){if(!IsMenuOpen())Gear=Gear>.5f?0.f:1.f;}
 void ToggleSpeedBrake(){if(!IsMenuOpen())SpeedBrake=SpeedBrake>.5f?0.f:1.f;}
 float TargetHeadYaw=0, TargetHeadPitch=0;
 FVector TargetLean=FVector::ZeroVector;
 void StartDynamics();
 void StopDynamics(bool Terminate);
 bool CanRetryDynamics();
 double LastDynamicsStart=-10;
 void Send(const TSharedRef<FJsonObject>& Message);
 void ResetAirborne();
 void ResetRunway();
 int32 RegionalStartIndex=0;
 void NextRegionalStart();
 void OpenCityMenu();
 void TravelToCity(int32 Id);
 UPROPERTY() UFlightlineCityScenery* CityScenery=nullptr;
 int32 CityStartId=0,VRSelectedCity=0;bool CityCommandRead=false;
 TArray<TSharedPtr<FFlightlineCityChoice>> CityChoices;
 TArray<TSharedPtr<FFlightlineCityChoice>> FilteredCityChoices;
 TSharedPtr<SComboBox<TSharedPtr<FFlightlineCityChoice>>> CityCombo;
 void FilterCityChoices(const FString& Query);
 TSharedPtr<FFlightlineCityChoice> SelectedCityChoice;
 void ToggleRouteGuides();
 void CycleRouteDestination();
 UPROPERTY() UFlightlineRouteGuides* RouteGuides=nullptr;
 void ToggleLandmarks();
 UPROPERTY() UFlightlineLandmarks* LandmarkLabels=nullptr;
 void ResetAircraft(bool Ground);
 void Pause();
 void KeyboardPause(){if(VR.bRequested&&bVRMenuOpen){bVRMenuOpen=false;SaveSession();}Pause();}
 void ToggleMouseCapture();
 void SetMouseReleased(bool Released);
 void ExitGame();
 void AdjustZoom(float Degrees);
 void ToggleFreeLook();
 void LookOn();
 void LookOff();
 void CenterHead();
 void CycleFlaps();
 void RetractFlapsKey();
 void AdjustFlaps(int Direction,bool Wrap=false);
 void ApplyTelemetry(const TSharedPtr<FJsonObject>& Message);
};



