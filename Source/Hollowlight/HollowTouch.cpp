// Hollowdark - on-screen touch buttons (see header)

#include "HollowTouch.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Button.h"
#include "Components/ButtonSlot.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/Border.h"
#include "Components/TextBlock.h"
#include "EngineUtils.h"
#include "HollowMenu.h"
#include "HollowUI.h"
#include "Kismet/GameplayStatics.h"
#include "Variant_SideScrolling/SideScrollingCharacter.h"

namespace
{
	const FLinearColor PadFill(0.02f, 0.03f, 0.06f, 0.42f);
	const FLinearColor PadEdge(0.75f, 0.84f, 1.0f, 0.55f);
	const FLinearColor PadOnFill(0.55f, 0.05f, 0.06f, 0.55f);   // sneak switched on: dark red, like the logo slash

	FSlateBrush RoundBrush(const FLinearColor& Fill, const FLinearColor& Edge)
	{
		FSlateBrush B;
		B.DrawAs = ESlateBrushDrawType::RoundedBox;
		B.TintColor = FSlateColor(Fill);
		B.OutlineSettings = FSlateBrushOutlineSettings(FVector4(0.f, 0.f, 0.f, 0.f), FSlateColor(Edge), 3.0f);
		B.OutlineSettings.RoundingType = ESlateBrushRoundingType::HalfHeightRadius;
		return B;
	}

	FButtonStyle PadStyle(const FLinearColor& Fill)
	{
		FButtonStyle S;
		S.SetNormal(RoundBrush(Fill, PadEdge));
		S.SetHovered(RoundBrush(Fill, PadEdge));
		S.SetPressed(RoundBrush(FLinearColor(0.25f, 0.35f, 0.6f, 0.6f), FLinearColor(1.f, 1.f, 1.f, 0.9f)));
		S.SetDisabled(RoundBrush(Fill, PadEdge));
		S.SetNormalPadding(FMargin(0.f));
		S.SetPressedPadding(FMargin(0.f));
		return S;
	}
}

UButton* UHollowTouchWidget::AddPad(UCanvasPanel* InRoot, const FText& Label, const FVector2D& Anchor, const FVector2D& Pos, float Size, int32 FontSize)
{
	UButton* B = WidgetTree->ConstructWidget<UButton>(UButton::StaticClass());
	B->SetStyle(PadStyle(PadFill));
	B->SetClickMethod(EButtonClickMethod::DownAndUp);
	B->SetTouchMethod(EButtonTouchMethod::DownAndUp);   // press fires on finger down, release on finger up (hold to walk)
	B->SetPressMethod(EButtonPressMethod::DownAndUp);
	UTextBlock* T = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass());
	T->SetText(Label);
	T->SetFont(HollowUI::Serif(FontSize, true, 40));
	T->SetColorAndOpacity(FSlateColor(FLinearColor(0.88f, 0.92f, 1.0f, 0.9f)));
	T->SetJustification(ETextJustify::Center);
	B->AddChild(T);
	if (UButtonSlot* BS = Cast<UButtonSlot>(T->Slot))
	{
		BS->SetHorizontalAlignment(HAlign_Center);
		BS->SetVerticalAlignment(VAlign_Center);
	}
	UCanvasPanelSlot* S = InRoot->AddChildToCanvas(B);
	S->SetAnchors(FAnchors(Anchor.X, Anchor.Y));
	S->SetAlignment(FVector2D(0.5f, 0.5f));
	S->SetPosition(Pos);
	S->SetSize(FVector2D(Size, Size));
	return B;
}

TSharedRef<SWidget> UHollowTouchWidget::RebuildWidget()
{
	if (WidgetTree && !WidgetTree->RootWidget)
	{
		Root = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass());
		WidgetTree->RootWidget = Root;
		Root->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
		SetVisibility(ESlateVisibility::SelfHitTestInvisible);   // touches between the buttons go to the game

		// left thumb: drag pad (slide left / right to walk, down to drop)
		Pad = WidgetTree->ConstructWidget<UHollowMovePad>(UHollowMovePad::StaticClass());
		UCanvasPanelSlot* PS = Root->AddChildToCanvas(Pad);
		PS->SetAnchors(FAnchors(0.f, 1.f));
		PS->SetAlignment(FVector2D(0.f, 1.f));
		PS->SetPosition(FVector2D(0.f, 0.f));
		PS->SetSize(FVector2D(640.f, 520.f));

		// right thumb: jump (big), grab / use (hold), sneak (tap to switch on / off)
		UButton* J = AddPad(Root, NSLOCTEXT("Hollowlight", "TouchJump", "JUMP"), FVector2D(1.f, 1.f), FVector2D(-180.f, -200.f), 210.f, 26);
		J->OnPressed.AddDynamic(this, &UHollowTouchWidget::JumpDown);
		J->OnReleased.AddDynamic(this, &UHollowTouchWidget::JumpUp);
		UButton* U = AddPad(Root, NSLOCTEXT("Hollowlight", "TouchUse", "GRAB"), FVector2D(1.f, 1.f), FVector2D(-410.f, -150.f), 165.f, 22);
		U->OnPressed.AddDynamic(this, &UHollowTouchWidget::UseDown);
		U->OnReleased.AddDynamic(this, &UHollowTouchWidget::UseUp);
		SneakButton = AddPad(Root, NSLOCTEXT("Hollowlight", "TouchSneak", "SNEAK"), FVector2D(1.f, 1.f), FVector2D(-230.f, -420.f), 140.f, 18);
		SneakButton->OnPressed.AddDynamic(this, &UHollowTouchWidget::SneakTap);

		// top-left: pause
		UButton* P = AddPad(Root, FText::FromString(TEXT("II")), FVector2D(0.f, 0.f), FVector2D(90.f, 80.f), 100.f, 26);
		P->OnClicked.AddDynamic(this, &UHollowTouchWidget::PauseTap);
	}
	return Super::RebuildWidget();
}

ASideScrollingCharacter* UHollowTouchWidget::Kid() const
{
	return Cast<ASideScrollingCharacter>(UGameplayStatics::GetPlayerCharacter(this, 0));
}

void UHollowTouchWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	ASideScrollingCharacter* C = Kid();

	bool bBlocked = !C || !C->InputEnabled() || UGameplayStatics::IsGamePaused(this);
	if (!bBlocked)
	{
		for (TActorIterator<AHollowMenu> It(GetWorld()); It; ++It)
		{
			bBlocked |= It->IsBlockingPlay();
		}
	}
	if (bBlocked == bShown)
	{
		bShown = !bBlocked;
		// hide the buttons, not this widget: a collapsed widget stops ticking and would never come back
		if (Root) { Root->SetVisibility(bShown ? ESlateVisibility::SelfHitTestInvisible : ESlateVisibility::Collapsed); }
		if (!bShown)
		{
			// a menu opened under a held finger: let go of everything so he doesn't keep walking
			bLeft = bRight = false;
			if (Pad) { Pad->ResetPad(); }
			bPadDown = false;
			if (C)
			{
				C->DoJumpEnd();
				C->SetGrabHeld(false);
				C->DoDrop(0.0f);
			}
		}
	}
	if (!bShown || !C)
	{
		return;
	}
	const float Move = FMath::Clamp((bRight ? 1.0f : 0.0f) - (bLeft ? 1.0f : 0.0f) + (Pad ? Pad->GetMove() : 0.0f), -1.0f, 1.0f);
	const bool bDownNow = Pad && Pad->IsDown();
	if (bDownNow != bPadDown)
	{
		bPadDown = bDownNow;
		C->DoDrop(bPadDown ? 1.0f : 0.0f);
	}
	if (Move != 0.0f)
	{
		C->DoMove(Move);
	}
	C->SetSneakHeld(bSneakOn);
}

void UHollowTouchWidget::LeftDown() { bLeft = true; }
void UHollowTouchWidget::LeftUp() { bLeft = false; }
void UHollowTouchWidget::RightDown() { bRight = true; }
void UHollowTouchWidget::RightUp() { bRight = false; }

void UHollowTouchWidget::JumpDown() { if (ASideScrollingCharacter* C = Kid()) { C->DoJumpStart(); } }
void UHollowTouchWidget::JumpUp() { if (ASideScrollingCharacter* C = Kid()) { C->DoJumpEnd(); } }

void UHollowTouchWidget::UseDown()
{
	if (ASideScrollingCharacter* C = Kid())
	{
		C->SetGrabHeld(true);
		C->DoInteract();
	}
}

void UHollowTouchWidget::UseUp() { if (ASideScrollingCharacter* C = Kid()) { C->SetGrabHeld(false); } }
void UHollowTouchWidget::DropDown() { if (ASideScrollingCharacter* C = Kid()) { C->DoDrop(1.0f); } }
void UHollowTouchWidget::DropUp() { if (ASideScrollingCharacter* C = Kid()) { C->DoDrop(0.0f); } }

void UHollowTouchWidget::SneakTap()
{
	bSneakOn = !bSneakOn;
	if (SneakButton)
	{
		SneakButton->SetStyle(PadStyle(bSneakOn ? PadOnFill : PadFill));
	}
}

void UHollowTouchWidget::PauseTap()
{
	TActorIterator<AHollowMenu> It(GetWorld());
	if (It)
	{
		It->OpenMenu(true);
	}
}

// ---------------- drag pad

namespace
{
	constexpr float RingSize = 230.0f;
	constexpr float KnobSize = 100.0f;
	constexpr float DeadZone = 14.0f;     // px of slide before he starts walking
	constexpr float FullAt = 70.0f;       // px of slide for full speed
	constexpr float MaxKnob = 90.0f;
	const FVector2D HomeCenter(260.0f, 330.0f);
}

TSharedRef<SWidget> UHollowMovePad::RebuildWidget()
{
	if (WidgetTree && !WidgetTree->RootWidget)
	{
		UCanvasPanel* C = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass());
		WidgetTree->RootWidget = C;
		C->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
		SetVisibility(ESlateVisibility::Visible);   // the whole pad area takes the touch

		UBorder* Ring = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass());
		Ring->SetBrush(RoundBrush(PadFill, PadEdge));
		Ring->SetVisibility(ESlateVisibility::HitTestInvisible);
		RingSlot = C->AddChildToCanvas(Ring);
		RingSlot->SetSize(FVector2D(RingSize, RingSize));
		RingSlot->SetAlignment(FVector2D(0.5f, 0.5f));

		UTextBlock* Arrows = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass());
		Arrows->SetText(FText::FromString(TEXT("<            >")));
		Arrows->SetFont(HollowUI::Serif(30, true));
		Arrows->SetColorAndOpacity(FSlateColor(FLinearColor(0.88f, 0.92f, 1.0f, 0.75f)));
		Ring->SetContent(Arrows);
		Ring->SetHorizontalAlignment(HAlign_Center);
		Ring->SetVerticalAlignment(VAlign_Center);

		UBorder* Knob = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass());
		Knob->SetBrush(RoundBrush(FLinearColor(0.75f, 0.84f, 1.0f, 0.35f), FLinearColor(1.f, 1.f, 1.f, 0.8f)));
		Knob->SetVisibility(ESlateVisibility::HitTestInvisible);
		KnobSlot = C->AddChildToCanvas(Knob);
		KnobSlot->SetSize(FVector2D(KnobSize, KnobSize));
		KnobSlot->SetAlignment(FVector2D(0.5f, 0.5f));
		PlaceRing(HomeCenter, HomeCenter);
	}
	return Super::RebuildWidget();
}

void UHollowMovePad::PlaceRing(const FVector2D& Center, const FVector2D& KnobPos)
{
	if (RingSlot) { RingSlot->SetPosition(Center); }
	if (KnobSlot) { KnobSlot->SetPosition(KnobPos); }
}

void UHollowMovePad::ResetPad()
{
	Pointer = INDEX_NONE;
	MoveX = 0.0f;
	bDownHeld = false;
	PlaceRing(HomeCenter, HomeCenter);
}

FReply UHollowMovePad::Begin(const FGeometry& G, const FPointerEvent& E)
{
	if (Pointer != INDEX_NONE)
	{
		return FReply::Unhandled();
	}
	Pointer = E.GetPointerIndex();
	Start = G.AbsoluteToLocal(E.GetScreenSpacePosition());
	// keep the whole ring on the pad
	Start.X = FMath::Clamp(Start.X, RingSize * 0.5f, G.GetLocalSize().X - RingSize * 0.5f);
	Start.Y = FMath::Clamp(Start.Y, RingSize * 0.5f, G.GetLocalSize().Y - RingSize * 0.5f);
	PlaceRing(Start, Start);
	return FReply::Handled().CaptureMouse(TakeWidget());
}

FReply UHollowMovePad::Drag(const FGeometry& G, const FPointerEvent& E)
{
	if (Pointer == INDEX_NONE || E.GetPointerIndex() != Pointer)
	{
		return FReply::Unhandled();
	}
	FVector2D D = G.AbsoluteToLocal(E.GetScreenSpacePosition()) - Start;
	const float Ax = FMath::Abs(D.X);
	MoveX = Ax < DeadZone ? 0.0f : FMath::Sign(D.X) * FMath::Clamp((Ax - DeadZone) / (FullAt - DeadZone), 0.45f, 1.0f);
	bDownHeld = D.Y > 65.0f && D.Y > Ax;
	// the ring follows a finger that slides far past it, so turning back is always a short slide
	if (FMath::Abs(D.X) > MaxKnob)
	{
		const float Over = D.X - FMath::Sign(D.X) * MaxKnob;
		Start.X += Over;
		D.X -= Over;
	}
	PlaceRing(Start, Start + D.GetClampedToMaxSize(MaxKnob));
	return FReply::Handled();
}

FReply UHollowMovePad::End(const FPointerEvent& E)
{
	if (Pointer == INDEX_NONE || E.GetPointerIndex() != Pointer)
	{
		return FReply::Unhandled();
	}
	ResetPad();
	return FReply::Handled().ReleaseMouseCapture();
}

FReply UHollowMovePad::NativeOnTouchStarted(const FGeometry& G, const FPointerEvent& E) { return Begin(G, E); }
FReply UHollowMovePad::NativeOnTouchMoved(const FGeometry& G, const FPointerEvent& E) { return Drag(G, E); }
FReply UHollowMovePad::NativeOnTouchEnded(const FGeometry& G, const FPointerEvent& E) { return End(E); }
FReply UHollowMovePad::NativeOnMouseButtonDown(const FGeometry& G, const FPointerEvent& E) { return Begin(G, E); }
FReply UHollowMovePad::NativeOnMouseMove(const FGeometry& G, const FPointerEvent& E) { return Drag(G, E); }
FReply UHollowMovePad::NativeOnMouseButtonUp(const FGeometry& G, const FPointerEvent& E) { return End(E); }
