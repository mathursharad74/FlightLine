#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "FlightlineValidationDriver.generated.h"
class AFlightlinePawn;
class ACameraActor;
UCLASS()
class FLIGHTLINE_API UFlightlineValidationDriver : public UActorComponent {
 GENERATED_BODY()
public:
 UFlightlineValidationDriver();
 virtual void BeginPlay() override;
 virtual void TickComponent(float Dt,ELevelTick Type,FActorComponentTickFunction* Function) override;
 virtual void EndPlay(const EEndPlayReason::Type Reason) override;
private:
 AFlightlinePawn* Plane=nullptr;
 bool Benchmark=false,CabinCapture=false,MotionCapture=false,Enabled=false,Finished=false;
 bool ControlCapture=false;
 bool WaterQA=false,WaterInitialized=false;int32 WaterBurst=0;
 UPROPERTY() ACameraActor* WaterCamera=nullptr;
 void TickWaterQA();
 void CaptureWaterMetadata(const TSharedPtr<class FJsonObject>&);
 bool LiveFlight=false,LiveReset=false;
 bool RunwayQA=false,RunwayQALayersSet=false;
 int32 RunwayQATarget=0,RunwayQABurst=0;
 float RunwayQAMaxKnots=0;
 UPROPERTY() ACameraActor* RunwayQACamera=nullptr;
 void TickRunwayQA();
 int32 MaxCityParts=0;
 int32 MaxExtraParts=0,MaxDensityLevel=0;
 double LiveDuration=240,LastFrameTime=0,LiveDistance=0;
 FVector LivePrevious=FVector::ZeroVector;
 TArray<TSharedPtr<class FJsonValue>> HitchEvents;
 TArray<TSharedPtr<class FJsonValue>> MicroHitchEvents;
 TArray<double> StartupFrameMS;
 uint32 PresentPrevious=0,RefreshPrevious=0,PresentSamples=0,PresentIntervals=0,HeldRefreshes=0;
 int32 PresentResult=-1;
 void CapturePresentation();
 void TickLiveFlight();
 double Started=0,StageStarted=0;
 int32 Stage=0,CaptureIndex=0;
 int32 LastPoseStage=-1;
 FString Root,PendingName;
 TArray<double> FrameMS,GPUMS,GameMS,RenderMS,RHIMS;
 TArray<TSharedPtr<class FJsonValue>> Reports,Comparisons;
 TArray<FColor> PreviousPixels;
 FDelegateHandle CaptureHandle;
 void SetFixture();
 void FinishStage();
 void Finish();
 void OnPixels(int32 Width,int32 Height,const TArray<FColor>& Pixels);
};
