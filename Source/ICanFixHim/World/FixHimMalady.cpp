// I Can Fix Him - AI Game Jam 2026

#include "World/FixHimMalady.h"
#include "World/FixHimHunk.h"
#include "World/FixHimGesture.h"
#include "Player/FixHimPlayerController.h"
#include "Audio/FixHimSfxSubsystem.h"
#include "Core/FixHimAssets.h"
#include "Core/FixHimSaveSubsystem.h"
#include "Dialogue/FixHimDialogueSubsystem.h"
#include "Components/ArrowComponent.h"
#include "Components/BoxComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Engine.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Engine/World.h"
#include "EngineUtils.h"

AFixHimMalady::AFixHimMalady()
{
	Toggle = EInteractToggle::None;
	// The host breathes a soft glow (Tick) instead of the occasional shine wipe.
	bShine = false;

	HunkSpawn = CreateDefaultSubobject<UArrowComponent>(TEXT("HunkSpawn"));
	HunkSpawn->SetupAttachment(Root);
	HunkSpawn->SetRelativeLocation(FVector(140.f, 0.f, 0.f));
	HunkSpawn->ArrowColor = FColor(80, 160, 255);

	TalkSpot = CreateDefaultSubobject<UArrowComponent>(TEXT("TalkSpot"));
	TalkSpot->SetupAttachment(Root);
	TalkSpot->SetRelativeLocation(FVector(300.f, 0.f, 0.f));
	TalkSpot->SetRelativeRotation(FRotator(0.f, 180.f, 0.f));
	TalkSpot->ArrowColor = FColor(255, 80, 160);

	DialogueCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("DialogueCamera"));
	DialogueCamera->SetupAttachment(Root);
	DialogueCamera->SetRelativeLocation(FVector(450.f, -60.f, 80.f));
	DialogueCamera->SetRelativeRotation(FRotator(-5.f, 180.f, 0.f));
	DialogueCamera->SetFieldOfView(55.f);
	DialogueCamera->SetAutoActivate(true);

	GlowLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("GlowLight"));
	GlowLight->SetupAttachment(Root);
	GlowLight->SetIntensity(600.f);
	GlowLight->SetAttenuationRadius(260.f);
	GlowLight->SetCastShadows(false);
}

void AFixHimMalady::BeginPlay()
{
	Super::BeginPlay();
	if (!bBodyGlowOverlay && Body)
	{
		Body->SetOverlayMaterial(nullptr);
	}

	if (const UFixHimDialogueSubsystem* Dialogue = UFixHimDialogueSubsystem::Get(this))
	{
		if (const FHunkDefinition* Def = Dialogue->FindHunk(HunkId))
		{
			GlowColor = Def->GlowColor;
			HunkName = FText::FromString(Def->Name);

			FActorSpawnParameters Params;
			Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			Params.Owner = this;
			HunkScale = Def->Scale;
			HunkStandLocation = FindStandLocation(HunkSpawn->GetComponentLocation(), Def->Scale);
			Hunk = GetWorld()->SpawnActor<AFixHimHunk>(AFixHimHunk::StaticClass(), HunkStandLocation, HunkSpawn->GetComponentRotation(), Params);
			if (Hunk)
			{
				Hunk->ApplyDefinition(*Def);
			}
		}
	}

	GlowLight->SetLightColor(GlowColor);
	OutlineColor = GlowColor;
	if (ShineMID)
	{
		ShineMID->SetVectorParameterValue(TEXT("Color"), FMath::Lerp(GlowColor, FLinearColor::White, 0.25f));
	}

	BuildBrokenFx();
	if (Style == EMaladyStyle::Mold)
	{
		// The authored mold wraps several walls. Give each surface its own trace-only target
		// owned by this malady, so hover/click resolves to Malcolm without blocking movement.
		TArray<AActor*> AttachedActors;
		GetAttachedActors(AttachedActors);
		for (AActor* Attached : AttachedActors)
		{
			if (!Attached || !Attached->ActorHasTag(TEXT("AuthoredMoldDamage")))
			{
				continue;
			}
			TInlineComponentArray<UStaticMeshComponent*> Meshes(Attached);
			for (UStaticMeshComponent* Mesh : Meshes)
			{
				if (!Mesh->GetStaticMesh()) { continue; }
				const FBoxSphereBounds Bounds = Mesh->CalcBounds(Mesh->GetComponentTransform());
				UBoxComponent* Target = NewObject<UBoxComponent>(this);
				Target->SetupAttachment(Root);
				Target->SetBoxExtent(Bounds.BoxExtent.ComponentMax(FVector(1.f)));
				Target->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
				Target->SetCollisionResponseToAllChannels(ECR_Ignore);
				Target->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
				Target->SetGenerateOverlapEvents(false);
				Target->RegisterComponent();
				Target->SetWorldTransform(FTransform(Bounds.Origin));
			}
		}
	}
	if (bAutoFrameCamera)
	{
		FrameCamera();
	}
	RefreshRepairState();
}

FVector AFixHimMalady::FindStandLocation(const FVector& Around, float Scale) const
{
	// Drop onto whatever floor is below so level designers only need to get X/Y right.
	FHitResult Hit;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(FixHimStand), false, this);
	const FVector Start(Around.X, Around.Y, GetActorLocation().Z + 50.f);
	const FVector End(Around.X, Around.Y, Start.Z - 2000.f);
	const float FloorZ = GetWorld()->LineTraceSingleByChannel(Hit, Start, End, ECC_Visibility, Q) ? Hit.ImpactPoint.Z : 0.f;
	return FVector(Around.X, Around.Y, FloorZ + 92.f * Scale + 1.f);
}

FVector AFixHimMalady::GetTalkLocation(float CapsuleHalfHeight) const
{
	const FVector T = TalkSpot->GetComponentLocation();
	return FVector(T.X, T.Y, HunkStandLocation.Z - 92.f + CapsuleHalfHeight);
}

void AFixHimMalady::FrameCamera()
{
	// First-person framing: Rosie's eye height at the talk spot (a touch back so he fits), looking at his face.
	const FVector Head = HunkStandLocation + FVector(0.f, 0.f, 62.f);
	const FVector Talk = TalkSpot->GetComponentLocation();
	FVector Dir = Head - Talk;
	Dir.Z = 0.f;
	Dir = Dir.GetSafeNormal();
	FVector CamLoc = FVector(Talk.X, Talk.Y, HunkStandLocation.Z - 92.f + 160.f) - Dir * 40.f;

	// Head/hair top from the hunk's actual mesh (reference-pose bounds at his definition scale), not a fixed offset:
	// tall hunks (Lukey 1.06) lost their hair and eyes above the frame. Pitch so the top sits a margin below the
	// upper edge for the narrower of 16:9 and the live viewport (taller windows only gain headroom), then make sure
	// the eyes stay above the dialogue panel, stepping back if needed.
	float TopZ = HunkStandLocation.Z + 92.f * HunkScale + 6.f;
	if (Hunk && Hunk->GetMesh() && Hunk->GetMesh()->GetSkeletalMeshAsset())
	{
		const FBoxSphereBounds B = Hunk->GetMesh()->GetSkeletalMeshAsset()->GetBounds();
		const float MeshZ = Hunk->GetMesh()->GetRelativeLocation().Z;
		TopZ = HunkStandLocation.Z + (MeshZ + B.Origin.Z + B.BoxExtent.Z) * HunkScale;
	}
	const float EyeZ = TopZ - 17.f * HunkScale;
	float Aspect = 16.f / 9.f;
	if (GEngine && GEngine->GameViewport)
	{
		FVector2D Size;
		GEngine->GameViewport->GetViewportSize(Size);
		if (Size.Y > 1.f)
		{
			Aspect = FMath::Max(Aspect, Size.X / Size.Y);
		}
	}
	const float HalfV = FMath::Atan(FMath::Tan(FMath::DegreesToRadians(DialogueCamera->FieldOfView * 0.5f)) / Aspect);
	const float TopMargin = 0.08f;          // of the frame height, above the hair
	const float PanelTop = 0.34f;           // dialogue panel covers the lower third
	float FramedPitch = 0.f;
	for (int32 Step = 0; Step < 12; ++Step)
	{
		const float Dist = FMath::Max(40.f, FVector::Dist2D(CamLoc, HunkStandLocation));
		// screen-space y (tan units) of a height z for a camera pitched by P: tan(atan((z-cz)/d) - P)
		const float TopAng = FMath::Atan((TopZ - CamLoc.Z) / Dist);
		FramedPitch = TopAng - FMath::Atan(FMath::Tan(HalfV) * (1.f - 2.f * TopMargin));
		const float EyeScreen = FMath::Tan(FMath::Atan((EyeZ - CamLoc.Z) / Dist) - FramedPitch) / FMath::Tan(HalfV);
		if (EyeScreen > -1.f + 2.f * PanelTop + 0.1f)
		{
			break;
		}
		CamLoc -= Dir * 10.f;
	}

	// Small rooms: if a wall is between his face and the ideal spot, slide the camera in front of the wall.
	FHitResult Hit;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(FixHimDialogueCam), false, this);
	if (Hunk)
	{
		Q.AddIgnoredActor(Hunk);
	}
	// Rosie stands between the face and the camera; her capsule must not push the camera toward him.
	if (APlayerController* Player = GetWorld()->GetFirstPlayerController())
	{
		Q.AddIgnoredActor(Player->GetPawn());
	}
	if (GetWorld()->SweepSingleByChannel(Hit, Head, CamLoc, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(18.f), Q))
	{
		CamLoc = Hit.Location + (Head - CamLoc).GetSafeNormal() * 10.f;
	}
	// the wall sweep above may have moved the camera in: re-derive the pitch for where it actually is
	{
		const float Dist = FMath::Max(40.f, FVector::Dist2D(CamLoc, HunkStandLocation));
		FramedPitch = FMath::Atan((TopZ - CamLoc.Z) / Dist) - FMath::Atan(FMath::Tan(HalfV) * (1.f - 2.f * TopMargin));
	}
	FRotator Rot = (FVector(HunkStandLocation.X, HunkStandLocation.Y, CamLoc.Z) - CamLoc).Rotation();
	Rot.Pitch = FMath::RadiansToDegrees(FramedPitch);
	DialogueCamera->SetWorldLocationAndRotation(CamLoc, Rot);
}

void AFixHimMalady::ShowLine(const FDialogueView& View)
{
	if (!Hunk || View.HunkId != HunkId) return;
	// The wiring goes quiet several choices before the save commits the repair.
	if (View.Sfx.Contains(TEXT("FixComplete"))) bWiringQuiet = true;
	Hunk->ShowExpression(View);
	if (FoldFrame >= 0.f && View.Speaker == EDialogueSpeaker::Hunk && ReplyAt < 0.f)
		ReplyAt = FMath::Max(84.f, FoldFrame);
	if (View.bIsReturn || View.Gesture != TEXT("Fold") || bWiringQuiet ||
		!Hunk->IsPresent() || !Hunk->HasDeparture()) return;

	// He speaks the final word from inside the fuse box.
	FoldFrame = 0.f;
	Hunk->Disappear();
}

void AFixHimMalady::CalcCamera(float DeltaTime, FMinimalViewInfo& OutResult)
{
	Super::CalcCamera(DeltaTime, OutResult);
	if (!bEmptyPanel && FoldFrame < 0.f) return;
	// Follow his eyeline into the jump, then settle on the door before
	// the second click. Leave the normal dialogue camera untouched.
	const float Pan = bEmptyPanel ? 1.f : FMath::SmoothStep(30.f, 64.f, FoldFrame);
	const FVector Aim = Body->Bounds.Origin - FVector(0., 0., 13.);
	OutResult.Rotation = FMath::Lerp(OutResult.Rotation, (Aim - OutResult.Location).Rotation(), Pan);
	const float Push = bEmptyPanel ? 1.f : FMath::SmoothStep(45.f, 82.f, FoldFrame);
	OutResult.FOV = FMath::Lerp(OutResult.FOV, 34.f, Push);
}

namespace
{
	// One small fan authored in the plane of the fuse box. The short
	// leading particles also serve as its idle crackle when the door is open.
	struct FFuseSpark
	{
		float Start, Life;
		float Across, Out, Rise; // launch velocity in cm/s
		float Width;
		bool bWarm;
	};

	constexpr FFuseSpark FuseSparks[] = {
		{.00f, .28f, -39, 45,   4, .84f, false},
		{.04f, .41f,  18, 26,  40, .73f, true},
		{.07f, .36f, -62, 35,  52, .66f, true},
		{.14f, .24f,  26, 39, -24, .58f, false},
		{.02f, .68f, -81, 37,  16, .78f, true},
		{.05f, .58f, -96, 58,  57, .58f, false},
		{.06f, .59f, -25, 48, -15, .72f, true},
		{.09f, .65f, -47, 65,  76, .81f, false},
		{.12f, .64f, -88, 46,  33, .68f, true},
		{.15f, .64f, -53, 36,  84, .64f, true},
		{.15f, .55f, -38, 27,  12, .89f, false},
		{.18f, .60f,   6, 20, -14, .64f, true},
		{.19f, .62f, -66, 59,  28, .73f, true},
		{.22f, .64f,-117, 69,  47, .62f, true},
		{.23f, .59f, -34, 21,  41, .64f, false},
		{.26f, .63f, -49, 51,  54, .83f, true},
		{.31f, .54f, -21, 25,  -6, .64f, true},
		{.35f, .58f, -66, 37,  24, .54f, false},
		{.02f, .73f, -38, 46,  66, .59f, true},
		{.07f, .67f,   9, 43,  32, .63f, true},
		{.09f, .58f, -62, 38,  -5, .54f, false},
		{.11f, .65f,-125, 57,  12, .71f, true},
		{.13f, .53f,-102, 33,  -4, .59f, true},
		{.26f, .61f, -64, 26, -41, .61f, false},
	};
}

void AFixHimMalady::FindPanelDoor()
{
	if (HunkId == TEXT("wyatt") && !PanelDoor.IsValid())
	{
		// Find the actual hinged mesh. Actor labels are unavailable in a cooked game.
		for (TActorIterator<AFixHimInteractable> It(GetWorld()); It; ++It)
		{
			const UStaticMesh* Mesh = It->Body ? It->Body->GetStaticMesh() : nullptr;
			if (Mesh && Mesh->GetFName() == TEXT("LV_FUSE_01_Door") &&
				FVector::DistSquared(It->GetActorLocation(), Body->Bounds.Origin) < FMath::Square(55.))
			{
				PanelDoor = *It;
				break;
			}
		}
	}
}

void AFixHimMalady::BuildFuseBox()
{
	FindPanelDoor();
	const FVector Out = GetActorForwardVector();
	const FVector Up = FVector::UpVector;
	const FVector Across = FVector::CrossProduct(Out, Up);
	// The center strip between the two rows of porcelain fuses sits in
	// front of the backplate, well above this fixture's interaction point.
	FuseOrigin = Body->Bounds.Origin + Out * 7. + Up * .45;
	FxLight = NewObject<UPointLightComponent>(this);
	FxLight->SetupAttachment(Root);
	FxLight->SetLightColor(FLinearColor(.28f, .57f, 1.f));
	FxLight->SetAttenuationRadius(82.f);
	FxLight->SetIntensity(0.f);
	FxLight->SetCastShadows(false);
	FxLight->RegisterComponent();
	FxLight->SetWorldLocation(FuseOrigin + Out * 8.);

	const auto* Anim = Hunk ? Cast<UFixHimGesture>(Hunk->GetMesh()->GetAnimInstance()) : nullptr;
	UStaticMesh* Plane = FixHim::Assets::ShapeMesh(TEXT("plane"));
	if (!Anim || !Anim->SparkArc || !Anim->SparkTrail || !Plane) return;
	auto Card = [&](UMaterialInterface* Material)
	{
		auto* Part = FixHim::Assets::AddEffectCard(*this, Plane, Material);
		BrokenFx.Add(Part);
		return Part;
	};
	FuseArc = UMaterialInstanceDynamic::Create(Anim->SparkArc, this);
	FuseArc->SetScalarParameterValue(TEXT("Fixture"), 1.f);
	Card(FuseArc)->SetWorldTransform(FTransform(FRotationMatrix::MakeFromXY(Across, Up).ToQuat(),
		FuseOrigin - Up * 6., FVector(.36, .36, 1.)));
	auto* Cool = UMaterialInstanceDynamic::Create(Anim->SparkTrail, this);
	auto* Warm = UMaterialInstanceDynamic::Create(Anim->SparkTrail, this);
	Warm->SetScalarParameterValue(TEXT("Warmth"), 1.f);
	for (const auto& Spark : FuseSparks) Card(Spark.bWarm ? Warm : Cool);
}

void AFixHimMalady::TickFuseBox(float Glint)
{
	if (!FxLight) return;
	const auto* Anim = Hunk ? Cast<UFixHimGesture>(Hunk->GetMesh()->GetAnimInstance()) : nullptr;
	using EClip = FEncounterGesture::EClip;
	const bool bOpen = !PanelDoor.IsValid() || PanelDoor->IsOn();
	const bool bLive = bOpen && !bWiringQuiet && Anim && !Anim->bWiringQuiet;
	const bool bIn = bLive && Anim->Encounter.Clip == EClip::Arrive;
	const bool bOut = bLive && Anim->Encounter.Clip == EClip::Depart;
	const bool bIdle = bLive && FoldFrame < 0.f && !Hunk->IsPresent() && !Hunk->IsTransitioning();
	// The panel shares the jump's clip time. The door closes on frame 63.
	const float Age = bIn ? (Anim->Encounter.Frame + FEncounterGesture::Lead) / 30.f :
		bOut ? (Anim->Encounter.Frame - 44.f) / 30.f : bIdle ? FMath::Fmod(FxTime, 1.7f) : -1.f;
	const float T = Age - (bOut ? .11f : .02f);
	auto Pulse = [T](float A, float B, float C)
	{
		return FMath::SmoothStep(A, B, T) - FMath::SmoothStep(B, C, T);
	};
	const float Flash = Pulse(0.f, .062f, .21f) + .80f * Pulse(.11f, .18f, bIn ? 1.02f : .38f);
	const float Light = (bIdle ? .17f : 1.f) * Flash;
	FxLight->SetIntensity(Glint + Light * 276.f);
	if (!FuseArc) return;
	const float Power = Light * 5.5f + Glint / 450.f;
	BrokenFx[0]->SetVisibility(Power > .01f);
	if (Power > .01f)
	{
		FuseArc->SetScalarParameterValue(TEXT("Power"), Power);
		FuseArc->SetScalarParameterValue(TEXT("Contact"), FxTime);
	}

	const FVector Out = GetActorForwardVector();
	const FVector Up = FVector::UpVector;
	const FVector Across = FVector::CrossProduct(Out, Up);
	const int32 Count = bIn ? UE_ARRAY_COUNT(FuseSparks) : bOut ? 10 : 4;
	for (int32 I = 0; I < int32(UE_ARRAY_COUNT(FuseSparks)); ++I)
	{
		const auto& S = FuseSparks[I];
		auto* Trail = BrokenFx[I + 1].Get();
		// Late emissions keep the last sparks in the air at touchdown.
		const float Time = T - (bIn ? .049f + S.Start * 1.36f : S.Start);
		const float Life = bIn ? S.Life : S.Life * .72f;
		const bool bVisible = I < Count && Time >= 0.f && Time < Life;
		Trail->SetVisibility(bVisible);
		if (!bVisible) continue;
		const float Drag = FMath::Exp(-1.45f * Time);
		const FVector Launch = (Across * S.Across + Out * S.Out + Up * S.Rise) * (bIdle ? .65 : 1.);
		const FVector Velocity = Launch * Drag - Up * (660. * Time);
		const FVector Point = FuseOrigin + Launch * ((1. - Drag) / 1.45) - Up * (330. * Time * Time);
		// As hot metal cools the long exposure contracts to a single mote.
		const float U = Time / Life;
		const float Fade = 1.f - FMath::SmoothStep(.76f, 1.f, U);
		const float Width = S.Width * Fade * (bIdle ? 1.f : 1.18f);
		const float Tail = 1.f - FMath::SmoothStep(.58f, .92f, U);
		const float Length = Width + FMath::Min(7.3f, float(Velocity.Size()) * .031f) * Tail;
		const FVector Axis = Velocity.GetSafeNormal();
		const FQuat Facing = FRotationMatrix::MakeFromXZ(Axis, Out).ToQuat();
		Trail->SetWorldTransform(FTransform(Facing, Point - Axis * (.32 * Length), FVector(Length, Width, 100.) * .01));
	}
}

void AFixHimMalady::BuildBrokenFx()
{
	const FVector O = FxOffset;
	switch (Style)
	{
	case EMaladyStyle::Leak:
	{
		TArray<AActor*> AttachedActors;
		GetAttachedActors(AttachedActors);
		bAuthoredLeak = AttachedActors.ContainsByPredicate([](const AActor* Actor)
			{ return Actor && Actor->ActorHasTag(TEXT("AuthoredLeakDamage")); });
		if (bAuthoredLeak)
		{
			// The level supplies the spill (a decal) and the catch bucket; only the moving water is built here.
			Drop = FixHim::Assets::AddShape(this, Root, TEXT("sphere"), LeakDripStart, FVector(1.f, 1.f, 1.3f), FLinearColor(0.7f, 0.8f, 0.85f));
			Drop->SetCastShadow(false);
			if (LeakDropMaterial)
			{
				Drop->SetMaterial(0, LeakDropMaterial);
			}
			else if (UMaterialInstanceDynamic* MID = FixHim::Assets::MakeTranslucent(Drop, FLinearColor(0.75f, 0.85f, 0.9f), 0.45f))
			{
				Drop->SetMaterial(0, MID);
			}
			BrokenFx.Add(Drop);
			if (LeakRippleMaterial)     // the ring lives in the material; without one there is no ripple
			{
				Ripple = FixHim::Assets::AddShape(this, Root, TEXT("plane"), LeakDripLanding + FVector(0.f, 0.f, 0.1f),
					FVector(LeakRippleDiameter, LeakRippleDiameter, 1.f), FLinearColor::White);
				Ripple->SetCastShadow(false);
				RippleMID = UMaterialInstanceDynamic::Create(LeakRippleMaterial, Ripple);
				Ripple->SetMaterial(0, RippleMID);
				BrokenFx.Add(Ripple);
			}
			LeakRng.Initialize(GetTypeHash(HunkId) + 3);
			BuildSpray();
			break;
		}
		Drop = FixHim::Assets::AddShape(this, Root, TEXT("sphere"), O, FVector(3.5f, 3.5f, 5.f), FLinearColor(0.5f, 0.8f, 1.f));
		FixHim::Assets::PaintComponent(Drop, FLinearColor(0.5f, 0.8f, 1.f), FLinearColor(0.1f, 0.25f, 0.4f));
		BrokenFx.Add(Drop);
		const float FloorZ = -GetActorLocation().Z + 0.6f;
		UStaticMeshComponent* Puddle = FixHim::Assets::AddShape(this, Root, TEXT("cylinder"), FVector(O.X + 25.f, O.Y, FloorZ), FVector(120.f, 90.f, 0.6f), FLinearColor(0.4f, 0.65f, 0.9f));
		if (UMaterialInstanceDynamic* MID = FixHim::Assets::MakeTranslucent(Puddle, FLinearColor(1.6f, 2.8f, 4.0f), 0.28f))
		{
			Puddle->SetMaterial(0, MID);
		}
		BrokenFx.Add(Puddle);
		break;
	}
	case EMaladyStyle::Mold:
	{
		TArray<AActor*> AttachedActors;
		GetAttachedActors(AttachedActors);
		if (AttachedActors.ContainsByPredicate([](const AActor* Actor)
			{ return Actor && Actor->ActorHasTag(TEXT("AuthoredMoldDamage")); }))
		{
			break;
		}
		FRandomStream Rng(GetTypeHash(HunkId) + 7);
		for (int32 i = 0; i < 14; ++i)
		{
			const FVector P = O + FVector(1.f, Rng.FRandRange(-85.f, 85.f), Rng.FRandRange(-70.f, 80.f));
			const float S = Rng.FRandRange(14.f, 48.f);
			const FLinearColor C = FMath::Lerp(FLinearColor(0.02f, 0.03f, 0.02f), FLinearColor(0.08f, 0.14f, 0.06f), Rng.FRand());
			BrokenFx.Add(FixHim::Assets::AddShape(this, Root, TEXT("sphere"), P, FVector(2.f, S, S * Rng.FRandRange(0.6f, 1.1f)), C));
		}
		break;
	}
	case EMaladyStyle::Wiring:
		BuildFuseBox();
		break;
	case EMaladyStyle::Tile:
	case EMaladyStyle::Glow:
	default:
		break;
	}
}

void AFixHimMalady::BuildSpray()
{
	if (LeakSprayTaps.IsEmpty())
	{
		return;
	}
	UStaticMesh* Sphere = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	if (!Sphere)
	{
		return;
	}
	Spray = NewObject<UInstancedStaticMeshComponent>(this, TEXT("LeakSpray"));
	Spray->SetStaticMesh(Sphere);
	Spray->SetupAttachment(Root);
	Spray->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Spray->SetCastShadow(false);
	Spray->SetMobility(EComponentMobility::Movable);
	if (LeakDropMaterial)
	{
		Spray->SetMaterial(0, LeakDropMaterial);
	}
	else if (UMaterialInstanceDynamic* MID = FixHim::Assets::MakeTranslucent(Spray, FLinearColor(0.75f, 0.85f, 0.9f), 0.45f))
	{
		Spray->SetMaterial(0, MID);
	}
	Spray->RegisterComponent();
	// A fixed pool: dead drops are parked at zero scale, so the instance count never changes while it plays.
	SprayDrops.SetNum(48);
	for (int32 Index = 0; Index < SprayDrops.Num(); ++Index)
	{
		Spray->AddInstance(FTransform(FQuat::Identity, LeakSprayOrigin, FVector::ZeroVector));
	}
	Spray->SetVisibility(false);
	SprayRng.Initialize(GetTypeHash(HunkId) + 11);
	BrokenFx.Add(Spray);
}

bool AFixHimMalady::IsSprayTapOn() const
{
	for (const TSoftObjectPtr<AFixHimInteractable>& Tap : LeakSprayTaps)
	{
		if (const AFixHimInteractable* T = Tap.Get(); T && T->IsOn())
		{
			return true;
		}
	}
	return false;
}

void AFixHimMalady::TickSpray(float DeltaSeconds)
{
	if (!Spray)
	{
		return;
	}
	// The pipe takes a moment to pressurise and to run dry, so the fan swells and dies away rather than switching.
	SprayAlpha = FMath::FInterpConstantTo(SprayAlpha, IsSprayTapOn() ? 1.f : 0.f, DeltaSeconds, 1.5f);
	bool bAny = false;
	for (const FSprayDrop& D : SprayDrops)
	{
		bAny |= D.bAlive;
	}
	if (SprayAlpha <= 0.f && !bAny)
	{
		Spray->SetVisibility(false);
		return;
	}
	Spray->SetVisibility(true);

	const FVector Dir = LeakSprayDirection.GetSafeNormal(UE_SMALL_NUMBER, FVector::YAxisVector);
	const float Cone = FMath::DegreesToRadians(LeakSprayCone);
	SprayDebt += LeakSprayRate * SprayAlpha * DeltaSeconds;
	for (FSprayDrop& D : SprayDrops)
	{
		if (!D.bAlive && SprayDebt >= 1.f)
		{
			SprayDebt -= 1.f;
			D.bAlive = true;
			// a little jitter at the joint, a flat-ish fan, weaker pressure as the spray fades
			D.Location = LeakSprayOrigin + SprayRng.VRand() * 0.4f;
			D.Velocity = SprayRng.VRandCone(Dir, Cone, Cone * 0.55f) * SprayRng.FRandRange(LeakSpraySpeed.X, LeakSpraySpeed.Y) * FMath::Lerp(0.55f, 1.f, SprayAlpha);
			D.Size = SprayRng.FRandRange(0.0035f, 0.0068f);
		}
	}
	SprayDebt = FMath::Min(SprayDebt, 3.f);

	const FVector Gravity = GetActorTransform().InverseTransformVectorNoScale(FVector(0.f, 0.f, -980.f));
	for (int32 Index = 0; Index < SprayDrops.Num(); ++Index)
	{
		FSprayDrop& D = SprayDrops[Index];
		FTransform Xf(FQuat::Identity, LeakSprayOrigin, FVector::ZeroVector);
		if (D.bAlive)
		{
			D.Velocity += Gravity * DeltaSeconds;
			D.Location += D.Velocity * DeltaSeconds;
			if (D.Location.Z <= LeakSprayFloorZ)
			{
				D.bAlive = false;
			}
			else
			{
				// stretched along the flight direction, like the falling drip
				const float Speed = D.Velocity.Size();
				const FQuat Q = FRotationMatrix::MakeFromZ(D.Velocity / FMath::Max(Speed, 1.f)).ToQuat();
				Xf = FTransform(Q, D.Location, FVector(D.Size, D.Size, D.Size * FMath::Clamp(Speed / 60.f, 1.f, 2.6f)));
			}
		}
		Spray->UpdateInstanceTransform(Index, Xf, false, false, true);
	}
	Spray->MarkRenderStateDirty();
}

void AFixHimMalady::RefreshRepairState()
{
	const UFixHimSaveSubsystem* Save = UFixHimSaveSubsystem::Get(this);
	const FHunkProgress* P = Save ? Save->FindHunk(HunkId) : nullptr;
	const bool bWasRepaired = bRepaired;
	bRepaired = P && P->bFixed;
	// Only the ending where Wyatt stays has a live conversation on a return visit.
	bEmptyPanel = bRepaired && HunkId == TEXT("wyatt") && P->Ending != TEXT("romance_success");
	bWiringQuiet = false;
	// A repair that happens while playing (not just loaded from the save): celebrate a good ending, sigh at a bad one.
	if (bRepairKnown && bRepaired && !bWasRepaired)
	{
		FixHim::SfxAt(this, P->Ending.EndsWith(TEXT("_success")) ? "FixComplete" : "RepairFail", GetActorLocation());
	}
	bRepairKnown = true;

	for (UStaticMeshComponent* Fx : BrokenFx)
	{
		if (Fx)
		{
			Fx->SetVisibility(!bRepaired && Style != EMaladyStyle::Wiring);
		}
	}
	if (FxLight)
	{
		FxLight->SetVisibility(!bRepaired);
	}
	// Level-authored nonblocking damage follows the same repair state as FX.
	TArray<AActor*> AttachedActors;
	GetAttachedActors(AttachedActors);
	for (AActor* Attached : AttachedActors)
	{
		if (Attached && Attached->ActorHasTag(TEXT("RepairDamage")))
		{
			Attached->SetActorHiddenInGame(bRepaired);
		}
		// Authored repaired-state art (e.g. the fuse box's mended wire) is the inverse: shown only once repaired.
		else if (Attached && Attached->ActorHasTag(TEXT("RepairFixed")))
		{
			Attached->SetActorHiddenInGame(!bRepaired);
		}
	}
}

void AFixHimMalady::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	FxTime += DeltaSeconds;

	// Subtle breathing glow: a little stronger while broken, slower and softer once repaired.
	const float Pulse = 0.5f + 0.5f * FMath::Sin(FxTime * (bRepaired ? 1.2f : 1.8f));
	const float Strength = bRepaired ? 0.15f + 0.2f * Pulse : 0.4f + 0.7f * Pulse;
	if (BodyMID)
	{
		BodyMID->SetVectorParameterValue(TEXT("Emissive"), GlowColor * Strength);
	}
	if (ShineMID)
	{
		ShineMID->SetScalarParameterValue(TEXT("Glow"), bRepaired ? 0.12f + 0.12f * Pulse : 0.25f + 0.3f * Pulse);
	}
	GlowLight->SetIntensity((bRepaired ? 150.f : 450.f) * (0.6f + 0.8f * Pulse));

	if (!bRepaired)
	{
		TickBrokenFx(DeltaSeconds);
	}
}

void AFixHimMalady::TickBrokenFx(float DeltaSeconds)
{
	switch (Style)
	{
	case EMaladyStyle::Leak:
		if (bAuthoredLeak && Drop)
		{
			// Intermittent drip: the drop swells at the pipe, falls freely (12.8 cm takes ~0.16 s) and leaves one
			// small ring on the bucket water. Cycle lengths vary a little so it never reads as a metronome.
			while (FxTime - LeakCycleStart >= LeakCyclePeriod)
			{
				LeakCycleStart += LeakCyclePeriod;
				LeakCyclePeriod = LeakRng.FRandRange(1.3f, 2.2f);
			}
			const float T = FxTime - LeakCycleStart;
			const float FormTime = 0.6f;
			const float FallDist = FMath::Max(0.f, LeakDripStart.Z - LeakDripLanding.Z);
			const float FallTime = FMath::Sqrt(2.f * FallDist / 980.f);
			const float RippleTime = 0.7f;
			if (T < FormTime)
			{
				// Swells from a bead to a full drop, sagging very slightly as it fills.
				const float Grow = FMath::Lerp(0.25f, 1.f, FMath::SmoothStep(0.f, 1.f, T / FormTime));
				Drop->SetVisibility(true);
				Drop->SetRelativeLocation(LeakDripStart - FVector(0.f, 0.f, 0.4f * Grow));
				Drop->SetRelativeScale3D(FVector(0.010f, 0.010f, 0.011f) * Grow);
			}
			else if (T < FormTime + FallTime)
			{
				const float Tf = T - FormTime;
				const FVector From = LeakDripStart - FVector(0.f, 0.f, 0.4f);
				const float Alpha = FallDist > 0.f ? FMath::Min(1.f, 0.5f * 980.f * Tf * Tf / FallDist) : 1.f;
				Drop->SetVisibility(true);
				Drop->SetRelativeLocation(FMath::Lerp(From, LeakDripLanding, Alpha));
				Drop->SetRelativeScale3D(FVector(0.009f, 0.009f, 0.014f));     // stretched while falling
			}
			else
			{
				Drop->SetVisibility(false);
			}
			if (Ripple)
			{
				const float Tr = T - FormTime - FallTime;
				const bool bRing = Tr >= 0.f && Tr < RippleTime;
				Ripple->SetVisibility(bRing);
				if (bRing && RippleMID)
				{
					RippleMID->SetScalarParameterValue(TEXT("Phase"), Tr / RippleTime);
				}
			}
			TickSpray(DeltaSeconds);
		}
		else if (Drop)
		{
			const float Period = 1.1f;
			const float T = FMath::Fmod(FxTime, Period) / Period;
			const float FallDist = FMath::Max(10.f, GetActorLocation().Z - 2.f + FxOffset.Z);
			const float Fall = T < 0.35f ? 0.f : FMath::Square((T - 0.35f) / 0.65f) * FallDist;
			Drop->SetRelativeLocation(FxOffset - FVector(0.f, 0.f, Fall));
			Drop->SetRelativeScale3D(FVector(0.035f, 0.035f, 0.05f) * (T < 0.35f ? FMath::Lerp(0.3f, 1.f, T / 0.35f) : 1.f));
		}
		break;
	case EMaladyStyle::Wiring:
	{
		float Glint = 0.f;
		if (FoldFrame >= 0.f)
		{
			const float Before = FoldFrame;
			FoldFrame += DeltaSeconds * 30.f;
			// Close after the jump, hold for ten frames, then open gently.
			auto Hinge = [&](float At, bool bOpen)
			{
				if (Before >= At || FoldFrame < At || !PanelDoor.IsValid()) return;
				PanelDoor->SetOn(bOpen);
				FixHim::SfxAt(this, bOpen ? TEXT("CabinetOpen") : TEXT("CabinetClose"),
					Body->Bounds.Origin, bOpen ? .18f : .46f);
			};
			Hinge(63.f, false);
			Hinge(82.f, true);
			Glint = 285.f * (FMath::SmoothStep(82.f, 91.f, FoldFrame) - FMath::SmoothStep(92.f, 112.f, FoldFrame));
			if (ReplyAt >= 0.f)
			{
				const float Beat = FoldFrame - ReplyAt;
				Glint += 380.f * (FMath::SmoothStep(1.f, 6.f, Beat) - FMath::SmoothStep(7.f, 23.f, Beat));
			}
		}
		TickFuseBox(Glint);
		break;
	}
	default:
		break;
	}
}

void AFixHimMalady::Interact(AFixHimPlayerController* Player)
{
	if (Player && Hunk)
	{
		PlayInteractSfx();
		Player->BeginEncounter(this);
	}
}

FName AFixHimMalady::DefaultInteractSfx(bool bNowOn) const
{
	FName Cue = TEXT("Interact");
	switch (Style)
	{
	case EMaladyStyle::Leak: Cue = TEXT("PipeClank"); break;
	case EMaladyStyle::Wiring: Cue = TEXT("Zap"); break;
	case EMaladyStyle::Mold: Cue = TEXT("Squelch"); break;
	case EMaladyStyle::Tile: Cue = TEXT("TileTap"); break;
	default: break;
	}
	const UFixHimSfxSubsystem* Sfx = UFixHimSfxSubsystem::Get(this);
	return !Sfx || Sfx->Has(Cue) ? Cue : FName(TEXT("Interact"));
}

bool AFixHimMalady::CanInteract() const
{
	if (!Super::CanInteract())
	{
		return false;
	}
	const UWorld* World = GetWorld();
	if (World && World->GetTimeSeconds() < InteractLockedUntil)
	{
		return false;
	}
	return !(Hunk && Hunk->IsTransitioning());
}

void AFixHimMalady::LockInteraction(float Seconds)
{
	if (const UWorld* World = GetWorld())
	{
		InteractLockedUntil = FMath::Max(InteractLockedUntil, World->GetTimeSeconds() + Seconds);
	}
}

EFixHimInteractionAction AFixHimMalady::GetInteractionAction() const
{
	const UFixHimSaveSubsystem* Save = UFixHimSaveSubsystem::Get(this);
	const FHunkProgress* P = Save ? Save->FindHunk(HunkId) : nullptr;
	return P && P->bMet && !bEmptyPanel ? EFixHimInteractionAction::Talk : EFixHimInteractionAction::Inspect;
}

FText AFixHimMalady::GetPrompt() const
{
	if (GetInteractionAction() == EFixHimInteractionAction::Inspect)
	{
		return NSLOCTEXT("FixHim", "InspectPrompt", "Inspect");
	}
	return FText::Format(NSLOCTEXT("FixHim", "TalkPrompt", "Talk to {0}"), HunkName);
}

void AFixHimMalady::SummonHunk()
{
	FoldFrame = ReplyAt = -1.f;
	FindPanelDoor();
	// The normal click is already through the open door. Also support direct visits.
	if (PanelDoor.IsValid() && !PanelDoor->IsOn()) PanelDoor->SetOn(true);
	if (HunkId.Equals(TEXT("malcolm"), ESearchCase::IgnoreCase))
	{
		for (TActorIterator<AFixHimInteractable> It(GetWorld()); It; ++It)
		{
			if (It->ToggleGroup == TEXT("MalcolmClosetDoors"))
			{
				// SetOn propagates to both doors. Snap even a partially animated door fully open
				// before the encounter pauses the world and computes its camera sightline.
				It->SetOn(true, true);
				break;
			}
		}
	}
	// Re-frame now rather than only at BeginPlay: doors (e.g. a closet hiding the fixture) may have been
	// opened since, and the wall-avoidance sweep should see the room as it is for this encounter.
	if (bAutoFrameCamera)
	{
		FrameCamera();
	}
	if (Hunk && !bEmptyPanel)
	{
		FRotator Facing = HunkSpawn->GetComponentRotation();
		if (HunkId.Equals(TEXT("wyatt"), ESearchCase::IgnoreCase))
		{
			// His talk spot is offset from the fuse box. Face the final camera position, including wall avoidance.
			FVector ToCamera = DialogueCamera->GetComponentLocation() - HunkStandLocation;
			ToCamera.Z = 0.f;
			if (!ToCamera.IsNearlyZero())
			{
				Facing = ToCamera.Rotation();
			}
		}
		Hunk->SetActorLocationAndRotation(HunkStandLocation, Facing);
		// Grow out of the glowing fixture itself.
		const FVector From = Body && Body->GetStaticMesh() ? Body->Bounds.Origin : GetActorLocation();
		Hunk->Appear(From, bRepaired);
	}
}

void AFixHimMalady::DismissHunk(bool bBubblePop)
{
	if (FoldFrame >= 0.f)
	{
		if (PanelDoor.IsValid() && !PanelDoor->IsOn()) PanelDoor->SetOn(true);
		FoldFrame = ReplyAt = -1.f;
	}
	if (Hunk)
	{
		Hunk->Disappear(bBubblePop);
	}
}

bool AFixHimMalady::IsHunkPresent() const
{
	return Hunk && Hunk->IsPresent();
}
