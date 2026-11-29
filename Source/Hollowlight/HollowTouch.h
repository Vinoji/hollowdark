// Hollowdark - on-screen touch buttons for phones (move, jump, grab/use, sneak, drop, pause)

#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "HollowTouch.generated.h"

class UButton;
class UTextBlock;
class UCanvasPanel;

/** Drag pad for the left thumb: put a finger down anywhere on it and slide left / right to walk (further = faster),
 *  slide down to drop. The ring jumps to where the finger lands; the knob follows the finger. */
UCLASS()
class UHollowMovePad : public UUserWidget
{
	GENERATED_BODY()

public:

	float GetMove() const { return MoveX; }
	bool IsDown() const { return bDownHeld; }
	void ResetPad();

protected:

	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual FReply NativeOnTouchStarted(const FGeometry& InGeometry, const FPointerEvent& InGestureEvent) override;
	virtual FReply NativeOnTouchMoved(const FGeometry& InGeometry, const FPointerEvent& InGestureEvent) override;
	virtual FReply NativeOnTouchEnded(const FGeometry& InGeometry, const FPointerEvent& InGestureEvent) override;
	virtual FReply NativeOnMouseButtonDown(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override;
	virtual FReply NativeOnMouseMove(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override;
	virtual FReply NativeOnMouseButtonUp(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override;

	FReply Begin(const FGeometry& G, const FPointerEvent& E);
	FReply Drag(const FGeometry& G, const FPointerEvent& E);
	FReply End(const FPointerEvent& E);
	void PlaceRing(const FVector2D& Center, const FVector2D& Knob);

	UPROPERTY(Transient) TObjectPtr<class UCanvasPanelSlot> RingSlot;
	UPROPERTY(Transient) TObjectPtr<class UCanvasPanelSlot> KnobSlot;

	int32 Pointer = INDEX_NONE;
	FVector2D Start = FVector2D::ZeroVector;
	float MoveX = 0.0f;
	bool bDownHeld = false;
};

/** Built in code, spawned by the side-scrolling player controller when touch controls are used.
 *  Hides itself while a menu, the comic or a freeze (child input off) is showing. */
UCLASS()
class UHollowTouchWidget : public UUserWidget
{
	GENERATED_BODY()

protected:

	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;

	UButton* AddPad(UCanvasPanel* Root, const FText& Label, const FVector2D& Anchor, const FVector2D& Pos, float Size, int32 FontSize);

	UFUNCTION() void LeftDown();
	UFUNCTION() void LeftUp();
	UFUNCTION() void RightDown();
	UFUNCTION() void RightUp();
	UFUNCTION() void JumpDown();
	UFUNCTION() void JumpUp();
	UFUNCTION() void UseDown();
	UFUNCTION() void UseUp();
	UFUNCTION() void DropDown();
	UFUNCTION() void DropUp();
	UFUNCTION() void SneakTap();
	UFUNCTION() void PauseTap();

	class ASideScrollingCharacter* Kid() const;

	UPROPERTY(Transient) TObjectPtr<UCanvasPanel> Root;
	UPROPERTY(Transient) TObjectPtr<UButton> SneakButton;
	UPROPERTY(Transient) TObjectPtr<UHollowMovePad> Pad;
	bool bPadDown = false;

	bool bLeft = false;
	bool bRight = false;
	bool bSneakOn = false;
	bool bShown = true;
};
