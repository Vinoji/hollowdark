// Hollowlight - a small on-screen key prompt (a rounded key cap with the key, a label under it), built in code.
// Placed over an interactable thing by its owner each frame (see AHollowPushBox::UpdatePrompt).

#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "HollowPrompt.generated.h"

class UTextBlock;

UCLASS()
class UHollowPromptWidget : public UUserWidget
{
	GENERATED_BODY()

public:

	/** Set before the widget is added to the screen */
	FText Key = FText::FromString(TEXT("F"));
	FText Label = FText::FromString(TEXT("PUSH / PULL"));

protected:

	virtual TSharedRef<SWidget> RebuildWidget() override;
};
