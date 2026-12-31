#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "FlightlineWeather.generated.h"
class FJsonValue;class UInstancedStaticMeshComponent;class USceneComponent;class UAudioComponent;class USoundWaveProcedural;class UExponentialHeightFogComponent;class UVolumetricCloudComponent;class UMaterialInstanceDynamic;class UDirectionalLightComponent;
UCLASS()
class FLIGHTLINE_API UFlightlineWeather : public UActorComponent {
 GENERATED_BODY()
public:
 UFlightlineWeather();
 void SetViewComponent(USceneComponent* Component){ViewComponent=Component;}
 void SetConditions(float Rain01,float Snow01,float VisibilityKm,float Cloud01,float WindFromDeg,float WindSpeedKts);
 void SetCloudQualityEnabled(bool Enabled){bDirty|=bCloudQualityEnabled!=Enabled;bCloudQualityEnabled=Enabled;}
 void SetWetnessSink(TFunction<void(float)> Sink){WetnessSink=MoveTemp(Sink);bDirty=true;}
 float GetRain() const{return Rain;}float GetSnow() const{return Snow;}float GetVisibilityKm() const{return Visibility;}
 static bool IsPrecipitationSheltered(float EastM,float NorthM){return EastM*EastM+NorthM*NorthM<36.f;}
 virtual void BeginPlay() override;
 virtual void TickComponent(float Dt,ELevelTick Type,FActorComponentTickFunction* Function) override;
private:
 UPROPERTY() USceneComponent* ViewComponent=nullptr;
 UPROPERTY() UInstancedStaticMeshComponent* RainMesh=nullptr;
 UPROPERTY() UInstancedStaticMeshComponent* SnowMesh=nullptr;
 UPROPERTY() UExponentialHeightFogComponent* Fog=nullptr;
 UPROPERTY() UAudioComponent* RainAudio=nullptr;
 UPROPERTY() USoundWaveProcedural* RainWave=nullptr;
 UPROPERTY() UVolumetricCloudComponent* CloudVolume=nullptr;
 UPROPERTY() UMaterialInstanceDynamic* CloudMaterial=nullptr;
 TFunction<void(float)> WetnessSink;
 TMap<TWeakObjectPtr<UDirectionalLightComponent>,FVector2D> SunIntensities;
 TArray<double> FrameSamples[3],GPUSamples[3];
 TArray<TSharedPtr<FJsonValue>> DiagnosticStates;
 TArray<uint8> Noise;
 float Rain=0,Snow=0,Visibility=40,Cloud=0,WindFrom=0,WindKts=0,Age=0,FollowAge=0;
 int32 CaptureIndex=0;bool bValidation=false,bDirty=true,bCloudQualityEnabled=true,bCloudBenchmark=false;
 void ApplyConditions();
};

