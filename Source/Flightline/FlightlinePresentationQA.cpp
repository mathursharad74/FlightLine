#include "FlightlineValidationDriver.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "UnrealClient.h"
#include "RHI.h"
#include "Framework/Application/SlateApplication.h"
#include "Rendering/SlateRenderer.h"
#include "Widgets/SWindow.h"
#if PLATFORM_WINDOWS
#include "Windows/AllowWindowsPlatformTypes.h"
THIRD_PARTY_INCLUDES_START
#include <dxgi.h>
THIRD_PARTY_INCLUDES_END
#include "Windows/HideWindowsPlatformTypes.h"
#endif
void UFlightlineValidationDriver::CapturePresentation(){
#if PLATFORM_WINDOWS
 if(!GEngine||!GEngine->GameViewport||!GEngine->GameViewport->Viewport)return;
 if(!FSlateApplication::IsInitialized())return;auto Window=GEngine->GameViewport->GetWindow();if(!Window.IsValid())return;
 auto* R=static_cast<FRHIViewport*>(FSlateApplication::Get().GetRenderer()->GetViewportResource(*Window));if(!R)return;
 auto* Swap=static_cast<IDXGISwapChain*>(R->GetNativeSwapChain());if(!Swap)return;
 DXGI_FRAME_STATISTICS S{};const HRESULT Result=Swap->GetFrameStatistics(&S);PresentResult=int32(Result);
 if(FAILED(Result)){PresentPrevious=RefreshPrevious=0;return;}
 if(!S.PresentCount||S.PresentCount==PresentPrevious)return;
 ++PresentSamples;
 if(PresentPrevious&&S.PresentCount==PresentPrevious+1&&S.PresentRefreshCount>=RefreshPrevious){++PresentIntervals;const uint32 Delta=S.PresentRefreshCount-RefreshPrevious;if(Delta>1)HeldRefreshes+=Delta-1;}
 PresentPrevious=S.PresentCount;RefreshPrevious=S.PresentRefreshCount;
#endif
}
