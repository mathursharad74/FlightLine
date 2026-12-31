#pragma once
#include "CoreMinimal.h"

// Opt-in local-cache bridge. No HTTP, hashing, archive extraction, or waiting in
// Ready/Tick. The separate cache process owns all remote transfer work.
namespace FlightlineCloud {
 FLIGHTLINE_API bool Enabled();
 FLIGHTLINE_API bool RelativePath(const FString& Absolute,const FString& ProjectRoot,FString& Out);
 // Source metadata decisions must not depend on whether an image has downloaded.
 FLIGHTLINE_API bool SourceImageExists(const FString& Path);
 FLIGHTLINE_API bool FitsBudget(int64 Core,int64 Cached,int64 Partial,int64 Incoming,int64 Limit=5000000000LL);
 struct FFrameBudget {uint64 Last=MAX_uint64;bool Used=false;bool Admit(uint64 Frame){if(Last!=Frame){Last=Frame;Used=false;}if(Used)return false;Used=true;return true;}bool AdmitLane(uint64 Frame,int32 Lane){return int32(Frame%2)==Lane&&Admit(Frame);}};
 FLIGHTLINE_API bool AllowSceneCommit(int32 Lane=0);
 struct FLIGHTLINE_API FReadLease { TArray<FString> Paths; ~FReadLease(); };
 using FLease=TSharedPtr<FReadLease,ESPMode::ThreadSafe>;
 FLIGHTLINE_API bool Ready(const TArray<FString>& Paths);
 FLIGHTLINE_API void Request(const TArray<FString>& Paths,int32 Priority=1);
 FLIGHTLINE_API FLease Pin(const TArray<FString>& Paths);
 FLIGHTLINE_API void Initialize();
 FLIGHTLINE_API void Shutdown();
 FLIGHTLINE_API void Tick(FVector Position,FVector Velocity);
 FLIGHTLINE_API FString Status();
}
