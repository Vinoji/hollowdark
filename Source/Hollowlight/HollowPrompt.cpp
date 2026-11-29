// Hollowlight - on-screen key prompt (see header)

#include "HollowPrompt.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Components/SizeBox.h"
#include "HollowUI.h"

TSharedRef<SWidget> UHollowPromptWidget::RebuildWidget()
{
	if (WidgetTree && !WidgetTree->RootWidget)
	{
		UVerticalBox* Column = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
		WidgetTree->RootWidget = Column;

		// the key cap: dark, rounded, pale outline
		USizeBox* Cap = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
		Cap->SetWidthOverride(46.0f);
		Cap->SetHeightOverride(46.0f);
		UBorder* KeyCap = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass());
		FSlateBrush Brush;
		Brush.DrawAs = ESlateBrushDrawType::RoundedBox;
		Brush.TintColor = FSlateColor(FLinearColor(0.02f, 0.03f, 0.05f, 0.78f));
		Brush.OutlineSettings = FSlateBrushOutlineSettings(FVector4(9.0f, 9.0f, 9.0f, 9.0f),
			FSlateColor(FLinearColor(0.86f, 0.92f, 1.0f, 0.95f)), 2.0f);
		Brush.OutlineSettings.RoundingType = ESlateBrushRoundingType::FixedRadius;
		KeyCap->SetBrush(Brush);
		KeyCap->SetHorizontalAlignment(HAlign_Center);
		KeyCap->SetVerticalAlignment(VAlign_Center);
		UTextBlock* KeyText = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass());
		KeyText->SetText(this->Key);
		KeyText->SetFont(HollowUI::Serif(24, true));
		KeyText->SetColorAndOpacity(FSlateColor(FLinearColor(0.92f, 0.95f, 1.0f)));
		KeyText->SetJustification(ETextJustify::Center);
		KeyCap->SetContent(KeyText);
		Cap->SetContent(KeyCap);
		UVerticalBoxSlot* CapSlot = Column->AddChildToVerticalBox(Cap);
		CapSlot->SetHorizontalAlignment(HAlign_Center);

		UTextBlock* LabelText = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass());
		LabelText->SetText(Label);
		LabelText->SetFont(HollowUI::Serif(16, true, 90));
		LabelText->SetColorAndOpacity(FSlateColor(FLinearColor(0.92f, 0.94f, 0.98f)));
		HollowUI::RedEdge(LabelText);
		LabelText->SetJustification(ETextJustify::Center);
		UVerticalBoxSlot* LabelSlot = Column->AddChildToVerticalBox(LabelText);
		LabelSlot->SetHorizontalAlignment(HAlign_Center);
		LabelSlot->SetPadding(FMargin(0.0f, 6.0f, 0.0f, 0.0f));
	}
	return Super::RebuildWidget();
}
