// Hollowlight - end of the demo (see header)

#include "HollowDemoEnd.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/TextBlock.h"
#include "Components/Image.h"
#include "Components/Button.h"
#include "Components/Overlay.h"
#include "Components/OverlaySlot.h"
#include "Components/SizeBox.h"
#include "HAL/PlatformProcess.h"
#include "HollowUI.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "EngineUtils.h"
#include "Components/LightComponent.h"
#include "Engine/ExponentialHeightFog.h"
#include "Variant_SideScrolling/SideScrollingCameraManager.h"

namespace
{
	UTextBlock* MakeText(UWidgetTree* Tree, UVerticalBox* Box, const FText& Text, int32 Size, int32 Spacing,
		const FLinearColor& Color, float PadTop)
	{
		UTextBlock* T = Tree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass());
		T->SetText(Text);
		T->SetFont(HollowUI::Serif(Size, false, Spacing));
		T->SetColorAndOpacity(FSlateColor(Color));
		T->SetJustification(ETextJustify::Center);
		T->SetRenderOpacity(0.0f);
		UVerticalBoxSlot* S = Box->AddChildToVerticalBox(T);
		S->SetHorizontalAlignment(HAlign_Center);
		S->SetPadding(FMargin(0.0f, PadTop, 0.0f, 0.0f));
		return T;
	}
}

TSharedRef<SWidget> UHollowEndWidget::RebuildWidget()
{
	if (WidgetTree && !WidgetTree->RootWidget)
	{
		UCanvasPanel* Root = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass());
		WidgetTree->RootWidget = Root;

		Black = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass());
		Black->SetBrushColor(FLinearColor::Black);
		Black->SetRenderOpacity(0.0f);
		UCanvasPanelSlot* BS = Root->AddChildToCanvas(Black);
		BS->SetAnchors(FAnchors(0.0f, 0.0f, 1.0f, 1.0f));
		BS->SetOffsets(FMargin(0.0f));

		UVerticalBox* Box = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
		UCanvasPanelSlot* VS = Root->AddChildToCanvas(Box);
		VS->SetAnchors(FAnchors(0.5f, 0.5f));
		VS->SetAlignment(FVector2D(0.5f, 0.5f));
		VS->SetAutoSize(true);

		const FLinearColor Pale(0.82f, 0.86f, 0.93f);
		// the brush logo from the title menu
		UImage* Logo = HollowUI::NewImage(WidgetTree, TEXT("/Game/UI/T_TitleLogo.T_TitleLogo"), FVector2D(900.0f, 900.0f * 667.0f / 1918.0f));
		Logo->SetRenderOpacity(0.0f);
		UVerticalBoxSlot* LS = Box->AddChildToVerticalBox(Logo);
		LS->SetHorizontalAlignment(HAlign_Center);
		Title = Logo;
		const bool bNext = Owner.IsValid() && !Owner->NextLevel.IsEmpty();
		Sub = MakeText(WidgetTree, Box, bNext ? Owner->ChapterDoneText : NSLOCTEXT("Hollowlight", "EndSub", "End of the demo.  Thank you for playing.\nTo be continued."),
			28, 60, Pale, 10.0f);
		HollowUI::RedEdge(Sub);
		// Wishlist on Steam: serif on the red brush stroke (like the selected menu item)
		Wishlist = WidgetTree->ConstructWidget<UButton>(UButton::StaticClass());
		FButtonStyle Style = Wishlist->GetStyle();
		for (FSlateBrush* Brush : {&Style.Normal, &Style.Hovered, &Style.Pressed})
		{
			Brush->DrawAs = ESlateBrushDrawType::NoDrawType;
		}
		Style.NormalPadding = FMargin(0.0f);
		Style.PressedPadding = FMargin(0.0f);
		Wishlist->SetStyle(Style);
		USizeBox* Size = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
		Size->SetMinDesiredWidth(470.0f);
		Size->SetHeightOverride(74.0f);
		UOverlay* Over = WidgetTree->ConstructWidget<UOverlay>(UOverlay::StaticClass());
		Size->SetContent(Over);
		UOverlaySlot* StrokeSlot = Over->AddChildToOverlay(HollowUI::NewImage(WidgetTree, TEXT("/Game/UI/T_BrushStroke.T_BrushStroke"),
			FVector2D(470.0f, 74.0f)));
		StrokeSlot->SetHorizontalAlignment(HAlign_Fill);
		StrokeSlot->SetVerticalAlignment(VAlign_Fill);
		WishlistText = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass());
		WishlistText->SetText((PLATFORM_ANDROID || PLATFORM_IOS ? NSLOCTEXT("Hollowlight", "WishlistTap", "Wishlist on Steam") : NSLOCTEXT("Hollowlight", "Wishlist", "Wishlist on Steam   [W]")));
		WishlistText->SetFont(HollowUI::Serif(26, true, 60));
		WishlistText->SetColorAndOpacity(FSlateColor(FLinearColor(0.97f, 0.97f, 1.0f)));
		WishlistText->SetShadowOffset(FVector2D(1.0f, 2.0f));
		WishlistText->SetShadowColorAndOpacity(FLinearColor(0.0f, 0.0f, 0.0f, 0.7f));
		UOverlaySlot* TextSlot = Over->AddChildToOverlay(WishlistText);
		TextSlot->SetHorizontalAlignment(HAlign_Center);
		TextSlot->SetVerticalAlignment(VAlign_Center);
		TextSlot->SetPadding(FMargin(70.0f, 0.0f, 70.0f, 2.0f));
		Wishlist->SetContent(Size);
		Wishlist->OnClicked.AddDynamic(this, &UHollowEndWidget::OnWishlist);
		Wishlist->SetRenderOpacity(0.0f);
		Wishlist->SetVisibility(ESlateVisibility::HitTestInvisible);
		UVerticalBoxSlot* WS = Box->AddChildToVerticalBox(Wishlist);
		WS->SetHorizontalAlignment(HAlign_Center);
		WS->SetPadding(FMargin(0.0f, 60.0f, 0.0f, 0.0f));

		const FText Again = PLATFORM_ANDROID || PLATFORM_IOS ? NSLOCTEXT("Hollowlight", "EndHintTap", "Tap to play again") : NSLOCTEXT("Hollowlight", "EndHint", "Press Space to play again");
		const FText Next = PLATFORM_ANDROID || PLATFORM_IOS ? NSLOCTEXT("Hollowlight", "NextHintTap", "Tap to continue") : NSLOCTEXT("Hollowlight", "NextHint", "Press Space to continue");
		Hint = MakeText(WidgetTree, Box, bNext ? Next : Again,
			22, 80, FLinearColor(0.92f, 0.95f, 1.0f), 34.0f);
		Hint->SetFont(HollowUI::Serif(22, true, 80));
		HollowUI::RedEdge(Hint);
		Credit = MakeText(WidgetTree, Box, NSLOCTEXT("Hollowlight", "EndCredit", "A LIFE GLITCH TOONS PRODUCTION"),
			12, 200, FLinearColor(0.45f, 0.47f, 0.52f), 60.0f);
	}
	return Super::RebuildWidget();
}

void UHollowEndWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	Age += InDeltaTime;
	auto Ramp = [this](float Start, float Length) { return FMath::Clamp((Age - Start) / Length, 0.0f, 1.0f); };
	if (Black) { Black->SetRenderOpacity(FMath::SmoothStep(0.0f, 1.0f, Ramp(0.0f, 3.0f))); }
	if (Title) { Title->SetRenderOpacity(Ramp(3.5f, 2.5f)); }
	if (Sub) { Sub->SetRenderOpacity(Ramp(6.5f, 2.0f)); }
	if (Credit) { Credit->SetRenderOpacity(Ramp(8.0f, 2.0f)); }
	if (Hint) { Hint->SetRenderOpacity(Ramp(10.0f, 1.5f) * (0.55f + 0.45f * FMath::Sin(Age * 2.0f))); }
	if (Wishlist)
	{
		const float In = Ramp(9.0f, 1.2f);
		const bool bHot = Wishlist->IsHovered();
		Wishlist->SetRenderOpacity(In);
		Wishlist->SetRenderTransformPivot(FVector2D(0.5f, 0.5f));
		Wishlist->SetRenderScale(FVector2D(bHot ? 1.05f : 1.0f));
		if (In > 0.5f && Wishlist->GetVisibility() != ESlateVisibility::Visible)
		{
			Wishlist->SetVisibility(ESlateVisibility::Visible);
		}
	}
}

void UHollowEndWidget::OnWishlist()
{
	if (Owner.IsValid())
	{
		Owner->OpenStore();
	}
}

void AHollowDemoEnd::OpenStore()
{
	// one page per press (a click and a key in the same moment open it once)
	if (Time - LastStoreTime > 2.0f)
	{
		FPlatformProcess::LaunchURL(*StoreURL, nullptr, nullptr);
		LastStoreTime = Time;
	}
	bStoreOpened = true;
}

AHollowDemoEnd::AHollowDemoEnd()
{
	PrimaryActorTick.bCanEverTick = true;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
}

void AHollowDemoEnd::UpdateReveal(float Alpha)
{
	if (!RevealActor)
	{
		return;
	}
	if (!bRevealInit)
	{
		bRevealInit = true;
		RevealScale = RevealActor->GetActorScale3D();
		TArray<ULightComponent*> Lights;
		RevealActor->GetComponents<ULightComponent>(Lights);
		TArray<AActor*> Kids;
		RevealActor->GetAttachedActors(Kids);
		for (AActor* K : Kids)
		{
			TArray<ULightComponent*> More;
			K->GetComponents<ULightComponent>(More);
			Lights.Append(More);
		}
		for (ULightComponent* L : Lights)
		{
			RevealLights.Add(TPair<TWeakObjectPtr<ULightComponent>, float>(L, L->Intensity));
		}
	}
	const float A = FMath::Clamp(Alpha, 0.0f, 1.0f);
	// opens like an eyelid: flat first, then a quick widening at the end
	const float Open = FMath::Max(0.02f, FMath::InterpEaseInOut(0.0f, 1.0f, A, 2.5f));
	RevealActor->SetActorScale3D(FVector(RevealScale.X, RevealScale.Y, RevealScale.Z * Open));
	for (const TPair<TWeakObjectPtr<ULightComponent>, float>& L : RevealLights)
	{
		if (L.Key.IsValid())
		{
			L.Key->SetIntensity(L.Value * A * A);
		}
	}
}

void AHollowDemoEnd::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	UpdateReveal(bEnded ? (Time - RevealDelay) / FMath::Max(RevealTime, 0.1f) : 0.0f);
	if (bEnded && RevealActor && RevealSound && !bRevealSound && Time > RevealDelay)
	{
		bRevealSound = true;
		UGameplayStatics::PlaySound2D(this, RevealSound, 1.0f, 0.5f);
	}

	ACharacter* Child = UGameplayStatics::GetPlayerCharacter(this, 0);
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (!Child || !PC)
	{
		return;
	}
	ASideScrollingCameraManager* Cam = Cast<ASideScrollingCameraManager>(PC->PlayerCameraManager);
	if (Cam && Cam->CameraXMaxBounds < CameraMaxX)
	{
		Cam->CameraXMaxBounds = CameraMaxX;      // let the camera follow him out of the lab and over the bridge
	}
	if (!bEnded)
	{
		if (Child->GetActorLocation().X > TriggerX)
		{
			bEnded = true;
			Child->DisableInput(PC);
			if (EndSound)
			{
				UGameplayStatics::PlaySound2D(this, EndSound);
			}
		}
		return;
	}

	Time += DeltaSeconds;
	// the closing shot: pull back and up, he keeps walking across the bridge
	if (Cam)
	{
		if (StartZoom < 0.0f)
		{
			StartZoom = Cam->CurrentZoom;
			StartZOffset = Cam->CameraZOffset;
		}
		const float A = FMath::SmoothStep(0.0f, 1.0f, FMath::Clamp(Time / FMath::Max(ZoomTime, 0.1f), 0.0f, 1.0f));
		Cam->CurrentZoom = FMath::Lerp(StartZoom, EndZoom, A);
		Cam->CameraZOffset = FMath::Lerp(StartZOffset, EndZOffset, A);
		if (Fogs.Num() == 0)
		{
			for (TActorIterator<AExponentialHeightFog> It(GetWorld()); It; ++It)
			{
				if (UExponentialHeightFogComponent* F = It->GetComponent())
				{
					Fogs.Add(TPair<TWeakObjectPtr<UExponentialHeightFogComponent>, float>(F, F->FogDensity));
				}
			}
		}
		for (const TPair<TWeakObjectPtr<UExponentialHeightFogComponent>, float>& F : Fogs)
		{
			if (F.Key.IsValid())
			{
				F.Key->SetFogDensity(F.Value * FMath::Lerp(1.0f, EndFogScale, A));
			}
		}
	}
	if (Time < WalkOutTime)
	{
		Child->AddMovementInput(FVector(1.0f, 0.0f, 0.0f), FMath::Lerp(0.6f, 0.35f, Time / WalkOutTime));
	}
	if (!Card && Time >= CardDelay)
	{
		Card = CreateWidget<UHollowEndWidget>(PC, UHollowEndWidget::StaticClass());
		if (Card)
		{
			Card->Owner = this;
			Card->AddToViewport(100);
			// the mouse can click "Wishlist"; keys still reach the game (Space = play again, W = wishlist)
			FInputModeGameAndUI Mode;
			Mode.SetHideCursorDuringCapture(false);
			PC->SetInputMode(Mode);
			PC->SetShowMouseCursor(true);
		}
	}
	if (!Card)
	{
		return;
	}
	const float CardTime = Time - CardDelay;

	if (CardTime > 9.0f && (PC->WasInputKeyJustPressed(EKeys::W) || PC->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Top)))
	{
		OpenStore();
	}
	// (no mouse click here: the mouse is for the Wishlist button)
	const bool bKey = PC->WasInputKeyJustPressed(EKeys::SpaceBar) || PC->WasInputKeyJustPressed(EKeys::Enter)
		|| PC->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Bottom)
		|| PC->WasInputKeyJustPressed(EKeys::F) || PC->WasInputKeyJustPressed(EKeys::D) || PC->WasInputKeyJustPressed(EKeys::A)
		|| PC->WasInputKeyJustPressed(EKeys::TouchKeys[0]);
	// after opening the store page the card waits for the player instead of restarting by itself
	if ((CardTime > SkipAfter && bKey) || (CardTime > RestartTime && !bStoreOpened))
	{
		// the next chapter (or this one again at the end of the demo), straight into play
		const FString Level = NextLevel.IsEmpty() ? UGameplayStatics::GetCurrentLevelName(this) : NextLevel;
		UGameplayStatics::OpenLevel(this, FName(*Level), true, TEXT("nomenu"));
	}
}
