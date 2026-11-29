#include "HollowIntro.h"

#include "HollowUI.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimationPoseData.h"
#include "Animation/AttributesRuntime.h"
#include "BonePose.h"
#include "Blueprint/WidgetTree.h"
#include "Components/AudioComponent.h"
#include "Components/Border.h"
#include "Components/Image.h"
#include "Components/Overlay.h"
#include "Components/OverlaySlot.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/ScaleBox.h"
#include "Components/SizeBox.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextBlock.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"

namespace
{
	constexpr float Fade = 1.4f;          // cross-fade between pictures
	constexpr float SlideTime = 0.75f;    // "next panel" slide
	constexpr float FlashTime = 0.45f;    // white flash cut
	constexpr float ObjectiveTime = 4.0f; // the objective card
	constexpr float LogoTime = 4.2f;      // the HOLLOWDARK title logo card before it
	constexpr float Tile = 512.f;         // Fx texture size
	const FLinearColor Red(0.86f, 0.06f, 0.04f);
	const FLinearColor Paper(0.95f, 0.93f, 0.89f);
	const FLinearColor Ink(0.03f, 0.03f, 0.035f);

	UOverlaySlot* FillSlot(UOverlay* Root, UWidget* W, const FMargin& Pad = FMargin(0.f))
	{
		UOverlaySlot* S = Root->AddChildToOverlay(W);
		S->SetHorizontalAlignment(HAlign_Fill);
		S->SetVerticalAlignment(VAlign_Fill);
		S->SetPadding(Pad);
		return S;
	}
}

// ------------------------------------------------------------------------------------------------ comic player

TSharedRef<SWidget> UHollowComicWidget::RebuildWidget()
{
	Build();
	return Super::RebuildWidget();
}

void UHollowComicWidget::Build()
{
	if (!WidgetTree || WidgetTree->RootWidget)
	{
		return;
	}
	UOverlay* Root = WidgetTree->ConstructWidget<UOverlay>();
	WidgetTree->RootWidget = Root;
	UBorder* Black = WidgetTree->ConstructWidget<UBorder>();
	Black->SetBrushColor(FLinearColor::Black);
	FillSlot(Root, Black);
	for (TObjectPtr<UScaleBox>* Box : { &Back, &Front })
	{
		*Box = WidgetTree->ConstructWidget<UScaleBox>();
		(*Box)->SetStretch(EStretch::ScaleToFill);
		UImage* Image = WidgetTree->ConstructWidget<UImage>();
		(*Box)->AddChild(Image);
		(Box == &Front ? FrontImage : BackImage) = Image;
		FillSlot(Root, *Box);
		(*Box)->SetRenderOpacity(0.f);
	}
	// moving details over the picture: two tiled layers (far / near) + a pulsing alarm tint
	for (TObjectPtr<UImage>* Layer : { &FxFar, &FxNear })
	{
		*Layer = WidgetTree->ConstructWidget<UImage>();
		FillSlot(Root, *Layer, FMargin(-2.f * Tile));
		(*Layer)->SetRenderOpacity(0.f);
		(*Layer)->SetVisibility(ESlateVisibility::HitTestInvisible);
	}
	AlarmTint = WidgetTree->ConstructWidget<UBorder>();
	AlarmTint->SetBrushColor(FLinearColor(1.f, 0.02f, 0.01f, 1.f));
	FillSlot(Root, AlarmTint);
	AlarmTint->SetRenderOpacity(0.f);

	// subtitles at the bottom (like the MazeRunner comic): a dark strip, the speaker's name in red over the line
	SubBox = WidgetTree->ConstructWidget<UBorder>();
	SubBox->SetBrushColor(FLinearColor(0.f, 0.f, 0.f, 0.55f));
	SubBox->SetPadding(FMargin(28.f, 10.f, 28.f, 14.f));
	UVerticalBox* SubColumn = WidgetTree->ConstructWidget<UVerticalBox>();
	SubSpeaker = WidgetTree->ConstructWidget<UTextBlock>();
	SubSpeaker->SetFont(HollowUI::Comic(24, 80));
	SubSpeaker->SetColorAndOpacity(FSlateColor(Red));
	SubColumn->AddChildToVerticalBox(SubSpeaker);
	SubLine = WidgetTree->ConstructWidget<UTextBlock>();
	SubLine->SetFont(HollowUI::Comic(32, 10));
	SubLine->SetColorAndOpacity(FSlateColor(Paper));
	SubLine->SetAutoWrapText(true);
	SubColumn->AddChildToVerticalBox(SubLine)->SetHorizontalAlignment(HAlign_Fill);
	SubBox->SetContent(SubColumn);
	UOverlaySlot* SubSlot = Root->AddChildToOverlay(SubBox);
	SubSlot->SetHorizontalAlignment(HAlign_Fill);
	SubSlot->SetVerticalAlignment(VAlign_Bottom);
	SubSlot->SetPadding(FMargin(230.f, 0.f, 230.f, 40.f));
	SubBox->SetRenderOpacity(0.f);
	SubBox->SetVisibility(ESlateVisibility::Hidden);

	SfxText = WidgetTree->ConstructWidget<UTextBlock>();
	FSlateFontInfo SfxFont = HollowUI::Comic(130, 40);
	SfxFont.OutlineSettings.OutlineSize = 6;
	SfxFont.OutlineSettings.OutlineColor = Paper;
	SfxText->SetFont(SfxFont);
	SfxText->SetColorAndOpacity(FSlateColor(Red));
	SfxText->SetShadowOffset(FVector2D(6.f, 6.f));
	SfxText->SetShadowColorAndOpacity(FLinearColor(0.f, 0.f, 0.f, 0.85f));
	UOverlaySlot* SfxSlot = Root->AddChildToOverlay(SfxText);
	SfxSlot->SetHorizontalAlignment(HAlign_Left);
	SfxSlot->SetVerticalAlignment(VAlign_Top);
	SfxText->SetRenderOpacity(0.f);

	FlashCard = WidgetTree->ConstructWidget<UBorder>();
	FlashCard->SetBrushColor(FLinearColor(1.f, 0.97f, 0.92f, 1.f));
	FillSlot(Root, FlashCard);
	FlashCard->SetRenderOpacity(0.f);

	TitleLogo = HollowUI::NewImage(WidgetTree, TEXT("/Game/UI/T_TitleLogo.T_TitleLogo"), FVector2D(1150.f, 1150.f * 667.f / 1918.f));
	UOverlaySlot* LogoSlot = Root->AddChildToOverlay(TitleLogo);
	LogoSlot->SetHorizontalAlignment(HAlign_Center);
	LogoSlot->SetVerticalAlignment(VAlign_Center);
	TitleLogo->SetRenderOpacity(0.f);
	TitleLogo->SetRenderTransformPivot(FVector2D(0.5f));

	ObjectiveText = WidgetTree->ConstructWidget<UTextBlock>();
	ObjectiveText->SetFont(HollowUI::Comic(66, 120));
	ObjectiveText->SetColorAndOpacity(FSlateColor(FLinearColor(0.95f, 0.93f, 0.9f)));
	HollowUI::RedEdge(ObjectiveText);
	UOverlaySlot* ObjSlot = Root->AddChildToOverlay(ObjectiveText);
	ObjSlot->SetHorizontalAlignment(HAlign_Center);
	ObjSlot->SetVerticalAlignment(VAlign_Center);
	ObjectiveText->SetRenderOpacity(0.f);

	SkipText = WidgetTree->ConstructWidget<UTextBlock>();
	SkipText->SetFont(HollowUI::Serif(18));
	SkipText->SetText(PLATFORM_ANDROID || PLATFORM_IOS ? NSLOCTEXT("Hollowlight", "IntroSkipTap", "Tap to skip") : NSLOCTEXT("Hollowlight", "IntroSkip", "Press any key to skip"));
	SkipText->SetColorAndOpacity(FSlateColor(FLinearColor(0.6f, 0.6f, 0.6f)));
	UOverlaySlot* SkipSlot = Root->AddChildToOverlay(SkipText);
	SkipSlot->SetHorizontalAlignment(HAlign_Right);
	SkipSlot->SetVerticalAlignment(VAlign_Bottom);
	SkipSlot->SetPadding(FMargin(0.f, 0.f, 40.f, 26.f));
	SkipText->SetRenderOpacity(0.f);
}

void UHollowComicWidget::Play(UHollowComicAsset* InComic)
{
	Build();
	Comic = InComic;
	SetIsFocusable(true);
	if (Comic && Comic->Music)
	{
		MusicSound = UGameplayStatics::SpawnSound2D(this, Comic->Music, Comic->MusicVolume, 1.f, 0.f, nullptr, true, false);
		if (MusicSound)
		{
			MusicSound->FadeIn(2.0f, Comic->MusicVolume);
		}
		CurrentMusic = Comic->Music;
	}
	StartPanel(0);
}

void UHollowComicWidget::AddCaption(const FText& Line, float Appear)
{
	CaptionLines.Add(Line);
	CaptionTimes.Add(Appear);
}

void UHollowComicWidget::ClearCaptions()
{
	CaptionLines.Reset();
	CaptionTimes.Reset();
	CaptionShown = -1;
	SubBox->SetRenderOpacity(0.f);
	SubBox->SetVisibility(ESlateVisibility::Hidden);
}

void UHollowComicWidget::SetFx(const FHollowComicPanel& Panel)
{
	FxTime = 0.f;
	UTexture2D* Tex = nullptr;
	if (Panel.Fx == EHollowComicFx::Rain)
	{
		Tex = Comic->RainTexture;
	}
	else if (Panel.Fx == EHollowComicFx::Snow || Panel.Fx == EHollowComicFx::Dust)
	{
		Tex = Comic->SnowTexture;
	}
	for (UImage* Layer : { FxFar.Get(), FxNear.Get() })
	{
		Layer->SetRenderOpacity(0.f);
		if (!Tex)
		{
			continue;
		}
		FSlateBrush Brush;
		Brush.SetResourceObject(Tex);
		Brush.ImageSize = FVector2D(Tile);
		Brush.Tiling = ESlateBrushTileType::Both;
		Brush.DrawAs = ESlateBrushDrawType::Image;
		Brush.TintColor = FSlateColor(Panel.FxTint);
		Layer->SetBrush(Brush);
	}
	AlarmTint->SetRenderOpacity(0.f);
}

void UHollowComicWidget::TickFx(const FHollowComicPanel& Panel, float Dt)
{
	FxTime += Dt;
	const float In = FMath::Clamp(PanelTime / 0.8f, 0.f, 1.f) * FMath::Clamp((Panel.Seconds - PanelTime) / 0.5f + 0.3f, 0.f, 1.f);
	// (speed x, speed y, scale, opacity) far / near
	FVector4f Far(0.f, 0.f, 0.f, 0.f), Near(0.f, 0.f, 0.f, 0.f);
	switch (Panel.Fx)
	{
	case EHollowComicFx::Rain: Far = FVector4f(160.f, 1300.f, 1.f, 0.35f); Near = FVector4f(260.f, 2100.f, 1.7f, 0.55f); break;
	case EHollowComicFx::Snow: Far = FVector4f(14.f, 55.f, 0.8f, 0.45f); Near = FVector4f(30.f, 110.f, 1.5f, 0.7f); break;
	case EHollowComicFx::Dust: Far = FVector4f(12.f, -22.f, 0.7f, 0.35f); Near = FVector4f(22.f, -45.f, 1.3f, 0.55f); break;
	default: break;
	}
	int32 Index = 0;
	for (UImage* Layer : { FxFar.Get(), FxNear.Get() })
	{
		const FVector4f& L = Index++ == 0 ? Far : Near;
		if (L.W <= 0.f)
		{
			Layer->SetRenderOpacity(0.f);
			continue;
		}
		const float Period = Tile * L.Z;
		const float Sway = Panel.Fx == EHollowComicFx::Rain ? 0.f : FMath::Sin(FxTime * 0.7f + Index) * 25.f;
		FWidgetTransform X;
		X.Scale = FVector2D(L.Z);
		X.Translation = FVector2D(FMath::Fmod(FxTime * L.X, Period) + Sway, FMath::Fmod(FxTime * L.Y, Period));
		Layer->SetRenderTransformPivot(FVector2D(0.5f));
		Layer->SetRenderTransform(X);
		Layer->SetRenderOpacity(L.W * In);
	}
	const float Pulse = 0.5f + 0.5f * FMath::Sin(FxTime * 5.0f);
	AlarmTint->SetRenderOpacity(Panel.Fx == EHollowComicFx::Alarm ? 0.32f * Pulse * Pulse * In : 0.f);
}

void UHollowComicWidget::StartPanel(int32 Index)
{
	if (PanelSound)
	{
		PanelSound->FadeOut(Fade, 0.f);
		PanelSound = nullptr;
	}
	PanelIndex = Index;
	PanelTime = 0.f;
	bSfxPlayed = false;
	SfxText->SetRenderOpacity(0.f);
	ClearCaptions();
	if (!Comic || !Comic->Panels.IsValidIndex(Index))
	{
		Skip();
		return;
	}
	const FHollowComicPanel& Panel = Comic->Panels[Index];
	// the current picture moves to the back layer, frozen where it was
	bBackValid = Front->GetRenderOpacity() > 0.f;
	BackImage->SetBrush(FrontImage->GetBrush());
	FrozenZoom = BackZoom;
	FrozenPan = BackPan;
	Place(Back, FrozenZoom, FrozenPan, bBackValid ? 1.f : 0.f);
	if (Panel.Image)
	{
		FrontImage->SetBrushFromTexture(Panel.Image, true);
	}
	Front->SetRenderOpacity(0.f);
	if (Panel.Sound)
	{
		PanelSound = UGameplayStatics::SpawnSound2D(this, Panel.Sound, Panel.SoundVolume, 1.f, 0.f, nullptr, true, false);
	}
	// music change: the old track fades out while the new one fades in
	if (Panel.Music && Panel.Music != CurrentMusic)
	{
		if (MusicSound)
		{
			MusicSound->FadeOut(2.5f, 0.f);
		}
		MusicSound = UGameplayStatics::SpawnSound2D(this, Panel.Music, Panel.MusicVolume, 1.f, 0.f, nullptr, true, false);
		if (MusicSound)
		{
			MusicSound->FadeIn(1.8f, Panel.MusicVolume);
		}
		CurrentMusic = Panel.Music;
	}
	SetFx(Panel);
	// captions share the panel's time, popping in one after the other
	const int32 NumLines = Panel.Lines.Num();
	const float Start = Panel.Cut == EHollowComicCut::Fade ? Fade * 0.7f : 0.9f;
	const float Each = NumLines > 0 ? FMath::Max(0.8f, (Panel.Seconds - Start - 1.2f) / NumLines) : 0.f;
	for (int32 L = 0; L < NumLines; ++L)
	{
		AddCaption(Panel.Lines[L], Start + L * Each);
	}
}

void UHollowComicWidget::Place(UScaleBox* Box, float Zoom, const FVector2D& Pan, float Opacity, float OffsetX)
{
	const FVector2D Size = GetCachedGeometry().GetLocalSize();
	FWidgetTransform Transform;
	Transform.Scale = FVector2D(Zoom);
	Transform.Translation = Pan * Size + FVector2D(OffsetX * Size.X, 0.f);
	Box->SetRenderTransformPivot(FVector2D(0.5f));
	Box->SetRenderTransform(Transform);
	Box->SetRenderOpacity(Opacity);
}

void UHollowComicWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	if (bDone || !Comic)
	{
		return;
	}
	const float Dt = FMath::Min(InDeltaTime, 0.25f);   // real time even at a low frame rate
	SkipText->SetRenderOpacity(FMath::FInterpConstantTo(SkipText->GetRenderOpacity(), EndTime < 0.f ? 0.5f : 0.f, Dt, 0.5f));
	if (EndTime >= 0.f)
	{
		// objective card: pictures and boxes fade to black, the words fade in, hold, fade out
		EndTime += Dt;
		const TArray<UWidget*> Layers = { Front.Get(), Back.Get(), FxFar.Get(), FxNear.Get(), AlarmTint.Get(), SubBox.Get(),
			SfxText.Get(), FlashCard.Get() };
		for (UWidget* W : Layers)
		{
			W->SetRenderOpacity(FMath::Max(0.f, W->GetRenderOpacity() - Dt * 1.5f));
		}
		// first the game's title logo (slowly growing), then the objective
		auto Card = [](float T, float Len) { return T < 0.f ? 0.f : T < 1.2f ? T / 1.2f : T < Len - 1.2f ? 1.f : FMath::Max(0.f, (Len - T) / 1.2f); };
		const float L = EndTime - 1.0f;
		TitleLogo->SetRenderOpacity(Card(L, LogoTime));
		TitleLogo->SetRenderScale(FVector2D(0.94f + 0.06f * FMath::Clamp(L / LogoTime, 0.f, 1.f)));
		const float T = L - LogoTime - 0.4f;
		ObjectiveText->SetRenderOpacity(Card(T, ObjectiveTime));
		if (T > ObjectiveTime)
		{
			Finish();
		}
		return;
	}
	const FHollowComicPanel& Panel = Comic->Panels[PanelIndex];
	PanelTime += Dt;
	const float Alpha = FMath::Clamp(PanelTime / FMath::Max(Panel.Seconds, 0.1f), 0.f, 1.f);
	const float Ease = FMath::InterpEaseInOut(0.f, 1.f, Alpha, 1.6f);
	FVector2D Pan = FMath::Lerp(Panel.StartPan, Panel.EndPan, Ease);
	if (Panel.Shake > 0.f)
	{
		const float Decay = FMath::Max(0.f, 1.f - PanelTime / 1.2f);
		Pan += FVector2D(FMath::Sin(PanelTime * 61.f), FMath::Cos(PanelTime * 47.f)) * Panel.Shake * Decay;
	}
	// the sound word shakes the picture too
	const float SfxT = PanelTime - Panel.SfxTime;
	if (!Panel.Sfx.IsEmpty() && SfxT > 0.f && SfxT < 0.5f)
	{
		Pan += FVector2D(FMath::Sin(SfxT * 90.f), FMath::Cos(SfxT * 70.f)) * 0.008f * (1.f - SfxT / 0.5f);
	}
	const float Zoom = FMath::Lerp(Panel.StartZoom, Panel.EndZoom, Ease);

	// the cut: fade, slide in from the right, or a white flash
	switch (Panel.Cut)
	{
	case EHollowComicCut::Slide:
	{
		const float A = FMath::Clamp(PanelTime / SlideTime, 0.f, 1.f);
		const float E = 1.f - FMath::Pow(1.f - A, 3.f);
		Place(Front, Zoom, Pan, 1.f, 1.f - E);
		Place(Back, FrozenZoom, FrozenPan, bBackValid && A < 1.f ? 1.f : 0.f, -0.35f * E);
		FlashCard->SetRenderOpacity(0.f);
		break;
	}
	case EHollowComicCut::Flash:
		Place(Front, Zoom, Pan, 1.f);
		Back->SetRenderOpacity(0.f);
		FlashCard->SetRenderOpacity(FMath::Max(0.f, 1.f - PanelTime / FlashTime));
		break;
	default:
		Place(Front, Zoom, Pan, FMath::Clamp(PanelTime / Fade, 0.f, 1.f));
		Back->SetRenderOpacity(bBackValid ? 1.f - FMath::Clamp(PanelTime / Fade, 0.f, 1.f) : 0.f);
		FlashCard->SetRenderOpacity(0.f);
		break;
	}
	BackZoom = Zoom;
	BackPan = Pan;
	TickFx(Panel, Dt);

	// subtitles: one line at a time at the bottom, replaced as the next line comes, fading out at the panel end
	int32 Want = -1;
	for (int32 i = 0; i < CaptionTimes.Num(); ++i)
	{
		if (PanelTime >= CaptionTimes[i])
		{
			Want = i;
		}
	}
	if (Want != CaptionShown && Want >= 0)
	{
		CaptionShown = Want;
		CaptionAge = 0.f;
		const FString All = CaptionLines[Want].ToString();
		FString Who, Say = All;
		const bool bSpeech = All.Split(TEXT("|"), &Who, &Say);
		SubSpeaker->SetText(FText::FromString(Who.ToUpper()));
		SubSpeaker->SetVisibility(bSpeech ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Collapsed);
		SubLine->SetText(FText::FromString(Say.TrimStartAndEnd()));
		SubLine->SetColorAndOpacity(FSlateColor(bSpeech ? Paper : FLinearColor(0.8f, 0.85f, 0.9f)));
		SubBox->SetVisibility(ESlateVisibility::HitTestInvisible);
	}
	CaptionAge += Dt;
	if (CaptionShown >= 0)
	{
		const float Out = FMath::Clamp((Panel.Seconds - PanelTime) / 0.35f, 0.f, 1.f);
		SubLine->SetRenderOpacity(FMath::Clamp(CaptionAge / 0.25f, 0.f, 1.f));
		SubBox->SetRenderOpacity(FMath::Min(FMath::Clamp(PanelTime - CaptionTimes[0], 0.f, 0.3f) / 0.3f, Out));
	}

	// the sound word bursts in big, settles, holds, fades
	if (!Panel.Sfx.IsEmpty() && SfxT >= 0.f)
	{
		if (!bSfxPlayed)
		{
			bSfxPlayed = true;
			SfxText->SetText(Panel.Sfx);
			if (Panel.SfxSound)
			{
				UGameplayStatics::PlaySound2D(this, Panel.SfxSound, 0.8f);
			}
		}
		const FVector2D Size = MyGeometry.GetLocalSize();
		const FVector2D Half = SfxText->GetDesiredSize() * 0.5f;
		const float S = SfxT < 0.12f ? FMath::Lerp(2.4f, 0.92f, SfxT / 0.12f) : SfxT < 0.25f ? FMath::Lerp(0.92f, 1.f, (SfxT - 0.12f) / 0.13f) : 1.f + 0.03f * (SfxT - 0.25f);
		FWidgetTransform X;
		X.Scale = FVector2D(S);
		X.Angle = -9.f;
		X.Translation = Panel.SfxPos * Size - Half + (SfxT < 0.4f ? FVector2D(FMath::Sin(SfxT * 80.f), FMath::Cos(SfxT * 65.f)) * 8.f : FVector2D::ZeroVector);
		SfxText->SetRenderTransformPivot(FVector2D(0.5f));
		SfxText->SetRenderTransform(X);
		SfxText->SetRenderOpacity(FMath::Clamp(SfxT / 0.06f, 0.f, 1.f) * FMath::Clamp((1.9f - SfxT) / 0.4f, 0.f, 1.f));
	}

	if (PanelTime >= Panel.Seconds)
	{
		if (Comic->Panels.IsValidIndex(PanelIndex + 1))
		{
			StartPanel(PanelIndex + 1);
		}
		else
		{
			Skip();
		}
	}
}

void UHollowComicWidget::Skip()
{
	if (EndTime < 0.f)
	{
		EndTime = 0.f;
		if (PanelSound)
		{
			PanelSound->FadeOut(1.0f, 0.f);
			PanelSound = nullptr;
		}
		if (Comic)
		{
			ObjectiveText->SetText(Comic->Objective);
		}
	}
	else if (EndTime > 1.5f)
	{
		Finish();     // a second press during the objective card starts the game
	}
}

void UHollowComicWidget::Finish()
{
	if (bDone)
	{
		return;
	}
	bDone = true;
	if (MusicSound)
	{
		MusicSound->FadeOut(2.0f, 0.f);
	}
	OnDone.ExecuteIfBound();
}

FReply UHollowComicWidget::NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent)
{
	Skip();
	return FReply::Handled();
}

FReply UHollowComicWidget::NativeOnMouseButtonDown(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent)
{
	Skip();
	return FReply::Handled();
}

// ------------------------------------------------------------------------------------------------ posed figure

AHollowPosedFigure::AHollowPosedFigure()
{
	PrimaryActorTick.bCanEverTick = false;
	Body = CreateDefaultSubobject<UPoseableMeshComponent>(TEXT("Body"));
	RootComponent = Body;
	Body->SetCastShadow(true);
}

void AHollowPosedFigure::SetBody(USkeletalMesh* Mesh, UMaterialInterface* Material)
{
	Body->SetSkinnedAssetAndUpdate(Mesh);
	if (Material)
	{
		for (int32 i = 0; i < Body->GetNumMaterials(); ++i)
		{
			Body->SetMaterial(i, Material);
		}
	}
	Local.Reset();
	if (Mesh)
	{
		Local = Mesh->GetRefSkeleton().GetRefBonePose();
	}
	ApplyLocal();
}

bool AHollowPosedFigure::PoseFromAnim(UAnimSequence* Anim, float Time)
{
	USkeletalMesh* Mesh = Cast<USkeletalMesh>(Body->GetSkinnedAsset());
	if (!Anim || !Mesh)
	{
		return false;
	}
	const FReferenceSkeleton& Ref = Mesh->GetRefSkeleton();
	TArray<FBoneIndexType> Required;
	for (int32 i = 0; i < Ref.GetNum(); ++i)
	{
		Required.Add(static_cast<FBoneIndexType>(i));
	}
	FMemMark Mark(FMemStack::Get());
	FBoneContainer Bones(Required, UE::Anim::FCurveFilterSettings(UE::Anim::ECurveFilterMode::DisallowAll), *Mesh);
	FCompactPose Pose;
	Pose.SetBoneContainer(&Bones);
	Pose.ResetToRefPose();
	FBlendedCurve Curve;
	Curve.InitFrom(Bones);
	UE::Anim::FStackAttributeContainer Attributes;
	FAnimationPoseData Data(Pose, Curve, Attributes);
	Anim->GetAnimationPose(Data, FAnimExtractContext(static_cast<double>(Time), false));
	Local = Ref.GetRefBonePose();
	for (FCompactPoseBoneIndex Index : Pose.ForEachBoneIndex())
	{
		const int32 MeshIndex = Bones.MakeMeshPoseIndex(Index).GetInt();
		if (Local.IsValidIndex(MeshIndex))
		{
			Local[MeshIndex] = Pose[Index];
		}
	}
	ApplyLocal();
	return true;
}

bool AHollowPosedFigure::RotateBone(FName Bone, FRotator Delta)
{
	USkeletalMesh* Mesh = Cast<USkeletalMesh>(Body->GetSkinnedAsset());
	const int32 Index = Mesh ? Mesh->GetRefSkeleton().FindBoneIndex(Bone) : INDEX_NONE;
	if (!Local.IsValidIndex(Index))
	{
		return false;
	}
	Local[Index].SetRotation((Local[Index].GetRotation() * Delta.Quaternion()).GetNormalized());
	ApplyLocal();
	return true;
}

bool AHollowPosedFigure::RotateBoneParent(FName Bone, FRotator Delta)
{
	USkeletalMesh* Mesh = Cast<USkeletalMesh>(Body->GetSkinnedAsset());
	const int32 Index = Mesh ? Mesh->GetRefSkeleton().FindBoneIndex(Bone) : INDEX_NONE;
	if (!Local.IsValidIndex(Index))
	{
		return false;
	}
	Local[Index].SetRotation((Delta.Quaternion() * Local[Index].GetRotation()).GetNormalized());
	ApplyLocal();
	return true;
}

void AHollowPosedFigure::ApplyLocal()
{
	USkeletalMesh* Mesh = Cast<USkeletalMesh>(Body->GetSkinnedAsset());
	if (!Mesh || Local.Num() != Mesh->GetRefSkeleton().GetNum())
	{
		return;
	}
	const FReferenceSkeleton& Ref = Mesh->GetRefSkeleton();
	TArray<FTransform> Space;
	Space.SetNum(Local.Num());
	for (int32 i = 0; i < Local.Num(); ++i)
	{
		const int32 Parent = Ref.GetParentIndex(i);
		Space[i] = Parent == INDEX_NONE ? Local[i] : Local[i] * Space[Parent];
	}
	for (int32 i = 0; i < Local.Num(); ++i)
	{
		Body->SetBoneTransformByName(Ref.GetBoneName(i), Space[i], EBoneSpaces::ComponentSpace);
	}
	// the editor world never ticks this component: push the pose to the renderer now
	Body->RefreshBoneTransforms();
	Body->MarkRenderTransformDirty();
	Body->MarkRenderDynamicDataDirty();
}

UStaticMeshComponent* AHollowPosedFigure::AddPart(UStaticMesh* Mesh, FName Socket, FTransform Offset, UMaterialInterface* Material)
{
	if (!Mesh)
	{
		return nullptr;
	}
	UStaticMeshComponent* Part = NewObject<UStaticMeshComponent>(this);
	Part->SetStaticMesh(Mesh);
	Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Part->SetupAttachment(Body, Socket);
	Part->SetRelativeTransform(Offset);
	if (Material)
	{
		for (int32 i = 0; i < Part->GetNumMaterials(); ++i)
		{
			Part->SetMaterial(i, Material);
		}
	}
	Part->RegisterComponent();
	AddInstanceComponent(Part);
	return Part;
}

UPoseableMeshComponent* AHollowPosedFigure::AddPosedPart(USkeletalMesh* Mesh, FName Socket, FTransform Offset, UMaterialInterface* Material)
{
	if (!Mesh)
	{
		return nullptr;
	}
	UPoseableMeshComponent* Part = NewObject<UPoseableMeshComponent>(this);
	Part->SetSkinnedAssetAndUpdate(Mesh);
	Part->SetupAttachment(Body, Socket);
	Part->SetRelativeTransform(Offset);
	Part->SetCastShadow(true);
	if (Material)
	{
		for (int32 i = 0; i < Part->GetNumMaterials(); ++i)
		{
			Part->SetMaterial(i, Material);
		}
	}
	Part->RegisterComponent();
	AddInstanceComponent(Part);
	return Part;
}

bool AHollowPosedFigure::RotatePartBone(UPoseableMeshComponent* Part, FName Bone, FRotator Delta)
{
	if (!Part || Part->GetBoneIndex(Bone) == INDEX_NONE)
	{
		return false;
	}
	// in the bone's own space: component-space rotation * delta, children follow
	const FTransform T = Part->GetBoneTransformByName(Bone, EBoneSpaces::ComponentSpace);
	FTransform N = T;
	N.SetRotation((T.GetRotation() * Delta.Quaternion()).GetNormalized());
	// children keep their offset to this bone
	USkinnedAsset* Asset = Part->GetSkinnedAsset();
	const FReferenceSkeleton& Ref = Asset->GetRefSkeleton();
	const int32 Index = Ref.FindBoneIndex(Bone);
	TArray<TPair<FName, FTransform>> Kids;
	for (int32 i = Index + 1; i < Ref.GetNum(); ++i)
	{
		int32 P = Ref.GetParentIndex(i);
		while (P != INDEX_NONE && P != Index)
		{
			P = Ref.GetParentIndex(P);
		}
		if (P == Index)
		{
			const FName Name = Ref.GetBoneName(i);
			Kids.Add({ Name, Part->GetBoneTransformByName(Name, EBoneSpaces::ComponentSpace).GetRelativeTransform(T) });
		}
	}
	Part->SetBoneTransformByName(Bone, N, EBoneSpaces::ComponentSpace);
	for (const TPair<FName, FTransform>& Kid : Kids)
	{
		Part->SetBoneTransformByName(Kid.Key, Kid.Value * N, EBoneSpaces::ComponentSpace);
	}
	Part->RefreshBoneTransforms();
	Part->MarkRenderDynamicDataDirty();
	return true;
}

void AHollowPosedFigure::ComputeSpace(TArray<FTransform>& Space) const
{
	const USkeletalMesh* Mesh = Cast<USkeletalMesh>(Body->GetSkinnedAsset());
	Space.SetNum(Local.Num());
	if (!Mesh)
	{
		return;
	}
	const FReferenceSkeleton& Ref = Mesh->GetRefSkeleton();
	for (int32 i = 0; i < Local.Num(); ++i)
	{
		const int32 Parent = Ref.GetParentIndex(i);
		Space[i] = Parent == INDEX_NONE ? Local[i] : Local[i] * Space[Parent];
	}
}

bool AHollowPosedFigure::AimBone(FName Bone, FName Child, FVector WorldTarget)
{
	USkeletalMesh* Mesh = Cast<USkeletalMesh>(Body->GetSkinnedAsset());
	if (!Mesh || Local.Num() != Mesh->GetRefSkeleton().GetNum())
	{
		return false;
	}
	const FReferenceSkeleton& Ref = Mesh->GetRefSkeleton();
	const int32 B = Ref.FindBoneIndex(Bone), C = Ref.FindBoneIndex(Child);
	if (B == INDEX_NONE || C == INDEX_NONE)
	{
		return false;
	}
	TArray<FTransform> Space;
	ComputeSpace(Space);
	const FTransform CW = Body->GetComponentTransform();
	const FVector T = CW.InverseTransformPosition(WorldTarget);
	const FVector From = Space[C].GetLocation() - Space[B].GetLocation();
	const FVector To = T - Space[B].GetLocation();
	if (From.IsNearlyZero() || To.IsNearlyZero())
	{
		return false;
	}
	const FQuat Delta = FQuat::FindBetweenVectors(From, To);
	const FQuat NewRot = Delta * Space[B].GetRotation();
	const int32 P = Ref.GetParentIndex(B);
	const FQuat ParentRot = P == INDEX_NONE ? FQuat::Identity : Space[P].GetRotation();
	Local[B].SetRotation((ParentRot.Inverse() * NewRot).GetNormalized());
	ApplyLocal();
	return true;
}

bool AHollowPosedFigure::ReachIK(FName Upper, FName Lower, FName End, FVector WorldTarget, FVector WorldPole)
{
	const FVector A = Body->GetSocketLocation(Upper), B = Body->GetSocketLocation(Lower), C = Body->GetSocketLocation(End);
	const float L1 = FVector::Dist(A, B), L2 = FVector::Dist(B, C);
	FVector Dir = WorldTarget - A;
	const float D = FMath::Clamp(static_cast<float>(Dir.Size()), 1.f, L1 + L2 - 0.1f);
	Dir.Normalize();
	const FVector Target = A + Dir * D;
	FVector Perp = (WorldPole - A) - Dir * FVector::DotProduct(WorldPole - A, Dir);
	if (!Perp.Normalize())
	{
		Perp = FVector::UpVector;
	}
	const float CosA = FMath::Clamp((L1 * L1 + D * D - L2 * L2) / (2.f * L1 * D), -1.f, 1.f);
	const float SinA = FMath::Sqrt(1.f - CosA * CosA);
	const FVector Elbow = A + Dir * CosA * L1 + Perp * SinA * L1;
	return AimBone(Upper, Lower, Elbow) && AimBone(Lower, End, Target);
}

bool AHollowPosedFigure::AimPartChain(UPoseableMeshComponent* Part, const TArray<FName>& Bones, const TArray<FVector>& Points)
{
	if (!Part || !Part->GetSkinnedAsset())
	{
		return false;
	}
	const FTransform CW = Part->GetComponentTransform();
	for (int32 i = 0; i + 1 < Bones.Num() && i < Points.Num(); ++i)
	{
		Part->RefreshBoneTransforms();
		const FTransform BT = Part->GetBoneTransformByName(Bones[i], EBoneSpaces::ComponentSpace);
		const FVector Next = Part->GetBoneTransformByName(Bones[i + 1], EBoneSpaces::ComponentSpace).GetLocation();
		const FVector From = Next - BT.GetLocation();
		const FVector To = CW.InverseTransformPosition(Points[i]) - BT.GetLocation();
		if (From.IsNearlyZero() || To.IsNearlyZero())
		{
			continue;
		}
		FTransform N = BT;
		N.SetRotation((FQuat::FindBetweenVectors(From, To) * BT.GetRotation()).GetNormalized());
		Part->SetBoneTransformByName(Bones[i], N, EBoneSpaces::ComponentSpace);
	}
	Part->RefreshBoneTransforms();
	Part->MarkRenderDynamicDataDirty();
	return true;
}

TArray<FName> AHollowPosedFigure::GetBoneNames() const
{
	TArray<FName> Names;
	if (const USkeletalMesh* Mesh = Cast<USkeletalMesh>(Body->GetSkinnedAsset()))
	{
		const FReferenceSkeleton& Ref = Mesh->GetRefSkeleton();
		for (int32 i = 0; i < Ref.GetNum(); ++i)
		{
			Names.Add(Ref.GetBoneName(i));
		}
	}
	return Names;
}

FVector AHollowPosedFigure::BoneLocation(FName Bone) const
{
	return Body->GetSocketLocation(Bone);
}
