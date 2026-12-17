// I Can Fix Him - AI Game Jam 2026

#include "World/FixHimHunk.h"
#include "World/FixHimFace.h"
#include "Dialogue/FixHimVoiceSubsystem.h"
#include "World/FixHimGesture.h"
#include "Animation/AnimSequence.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/PlayerController.h"
#include "ICanFixHim.h"
#include "Audio/FixHimSfxSubsystem.h"
#include "World/FixHimPuffFx.h"
#include "Core/FixHimAssets.h"
#include "Core/FixHimSettings.h"
#include "Dialogue/DialogueTypes.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/Texture.h"
#include "Engine/TextureRenderTarget2D.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimSequenceBase.h"
#include "Misc/PackageName.h"
#include "TimerManager.h"
#if WITH_EDITOR
#include "TextureCompiler.h"
#endif

AFixHimHunk::AFixHimHunk()
{
	PrimaryActorTick.bCanEverTick = true;
	AutoPossessAI = EAutoPossessAI::Disabled;
	AIControllerClass = nullptr;
	// Stay invisible from component registration onward, before BeginPlay loads any assets.
	SetActorHiddenInGame(true);
	SetActorEnableCollision(false);

	GetCapsuleComponent()->InitCapsuleSize(38.f, 92.f);
	GetCharacterMovement()->GravityScale = 0.f;
	GetCharacterMovement()->SetMovementMode(MOVE_None);

	GetMesh()->SetRelativeLocation(FVector(0.f, 0.f, -92.f));
	GetMesh()->SetRelativeRotation(FRotator(0.f, -90.f, 0.f));
	GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	PortraitMesh = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("PortraitMesh"));
	PortraitMesh->SetupAttachment(GetMesh());
	PortraitMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	PortraitMesh->SetCastShadow(false);
	PortraitMesh->SetVisibleInSceneCaptureOnly(true);

	PortraitCapture = CreateDefaultSubobject<USceneCaptureComponent2D>(TEXT("PortraitCapture"));
	PortraitCapture->SetupAttachment(GetCapsuleComponent());
	// Close on the face, slightly below eye level and tilted up at it. Mannequin head sits ~70cm above capsule centre.
	PortraitCapture->SetRelativeLocation(FVector(86.f, 6.f, 64.f));
	PortraitCapture->SetRelativeRotation(FRotator(5.f, 184.f, 0.f));
	PortraitCapture->FOVAngle = 26.f;
	PortraitCapture->bCaptureEveryFrame = false;
	PortraitCapture->bCaptureOnMovement = false;
	PortraitCapture->PrimitiveRenderMode = ESceneCapturePrimitiveRenderMode::PRM_UseShowOnlyList;
	PortraitCapture->CaptureSource = ESceneCaptureSource::SCS_SceneColorHDR;
}

void AFixHimHunk::BeginPlay()
{
	Super::BeginPlay();
	SetActorHiddenInGame(true);
	SetActorEnableCollision(false);

	const UFixHimSettings* S = UFixHimSettings::Get();
	if (USkeletalMesh* Mesh = S->HunkMesh.LoadSynchronous())
	{
		GetMesh()->SetSkeletalMesh(Mesh);
	}
	if (UClass* Anim = S->LocomotionAnimClass.LoadSynchronous())
	{
		GetMesh()->SetAnimInstanceClass(Anim);
	}

	PortraitTarget = NewObject<UTextureRenderTarget2D>(this);
	PortraitTarget->RenderTargetFormat = RTF_RGBA16f;
	PortraitTarget->ClearColor = FLinearColor(0.f, 0.f, 0.f, 1.f);
	PortraitTarget->InitAutoFormat(512, 512);
	PortraitTarget->UpdateResourceImmediate(true);
	PortraitCapture->TextureTarget = PortraitTarget;
	PortraitCapture->ShowOnlyComponent(PortraitMesh);

	// ApplyDefinition installs the final mesh and its fully dissolved materials while still hidden.
}

namespace
{
	/** Loads "/Game/Dir/Asset" or "/Game/Dir/Asset.Asset" (JSON paths may omit the object name). */
	template <typename T>
	T* LoadAssetPath(const FString& Path)
	{
		if (Path.IsEmpty())
		{
			return nullptr;
		}
		FString ObjectPath = Path;
		if (!FPackageName::GetShortName(ObjectPath).Contains(TEXT(".")))
		{
			ObjectPath += TEXT(".") + FPackageName::GetShortName(ObjectPath);
		}
		return TSoftObjectPtr<T>(FSoftObjectPath(ObjectPath)).LoadSynchronous();
	}
}

void AFixHimHunk::ApplyDefinition(const FHunkDefinition& Def)
{
	SetActorHiddenInGame(true);
	SetActorEnableCollision(false);
	bPresent = false;
	PopAnim = EPopAnim::None;
	GetWorldTimerManager().ClearTimer(StillTimer);
	bHasStill = false;
	// A new definition must not inherit dynamic materials from the previous mesh.
	StopExpressions();
	GetMesh()->EmptyOverrideMaterials();
	FormMIDs.Reset();
	Face.Reset();
	HunkId = Def.Id;
	BaseScale = Def.Scale;
	GlowColor = Def.GlowColor;
	Enter = ParseEntrance(Def.Entrance);
	Leave = Def.Exit.IsEmpty() ? Enter : ParseEntrance(Def.Exit);

	if (!Def.Mesh.IsEmpty())
	{
		USkeletalMesh* Model = LoadAssetPath<USkeletalMesh>(Def.Mesh);
		if (Model)
		{
			// A real character model: textured, has a face, no primitive dress-up needed.
			// It has its own skeleton, so the mannequin AnimBP can't drive it; loop its retargeted idle instead.
			GetMesh()->SetSkeletalMesh(Model);
			UAnimSequenceBase* Idle = LoadAssetPath<UAnimSequenceBase>(Def.Idle);
			UAnimSequence* Push = LoadAssetPath<UAnimSequence>(Def.PushGlasses);
			if (Push && Cast<UAnimSequence>(Idle) && Push->GetSkeleton() == Model->GetSkeleton()
				&& Idle->GetSkeleton() == Model->GetSkeleton() && GetMesh()->GetBoneIndex(TEXT("head")) != INDEX_NONE
				&& Model->FindMorphTarget(TEXT("GlassesSlip")) && Model->FindMorphTarget(TEXT("StaticLift"))
				&& Model->FindMorphTarget(TEXT("StaticFrizz")) && Model->FindMorphTarget(TEXT("StaticCoupling"))
				&& Model->FindMorphTarget(TEXT("StaticRootArc")) && Model->FindMorphTarget(TEXT("StaticTipArc")))
			{
				GetMesh()->SetAnimInstanceClass(UFixHimGesture::StaticClass());
				auto* Body = CastChecked<UFixHimGesture>(GetMesh()->GetAnimInstance());
				Body->Idle = CastChecked<UAnimSequence>(Idle);
				Body->Push = Push;
				auto Clip = [&](const FString& Path, float LastFrame) -> UAnimSequence*
				{
					if (Path.IsEmpty()) return nullptr;
					UAnimSequence* Asset = LoadAssetPath<UAnimSequence>(Path);
					if (Asset && Asset->GetSkeleton() == Model->GetSkeleton() &&
						FMath::IsNearlyEqual(Asset->GetPlayLength() * 30.f, LastFrame, .01f)) return Asset;
					UE_LOG(LogFixHim, Warning, TEXT("Invalid encounter sequence %s for %s"), *Path, *Def.Id);
					return nullptr;
				};
				Body->Arrive = Clip(Def.Arrive, FEncounterGesture::End);
				IdleTickOption = GetMesh()->VisibilityBasedAnimTickOption;
				Body->Depart = Clip(Def.Depart, FEncounterGesture::End);
				Body->Farewell = Clip(Def.Farewell, FEncounterGesture::End);
				Body->Sleeve = Clip(Def.Sleeve, 92.f);
				if (!Def.SleeveFire.IsEmpty()) Body->SleeveFire = LoadAssetPath<UMaterialInterface>(Def.SleeveFire);
				if (!Def.SparkArc.IsEmpty()) Body->SparkArc = LoadAssetPath<UMaterialInterface>(Def.SparkArc);
				if (!Def.SparkTrail.IsEmpty()) Body->SparkTrail = LoadAssetPath<UMaterialInterface>(Def.SparkTrail);
				if (!Body->Acting.Load(Def, *GetMesh()))
					UE_LOG(LogFixHim, Warning, TEXT("Dialogue poses unavailable for %s"), *Def.Id);
				if (!Def.QuietPush.IsEmpty())
				{
					UAnimSequence* Quiet = LoadAssetPath<UAnimSequence>(Def.QuietPush);
					if (Quiet && Quiet->GetSkeleton() == Model->GetSkeleton()) Body->QuietPush = Quiet;
					else UE_LOG(LogFixHim, Warning, TEXT("Invalid quiet push for %s"), *Def.Id);
				}
				Body->IdleTime = FMath::FRandRange(0.f, Idle->GetPlayLength());
			}
			else if (Idle)
			{
				if (!Def.PushGlasses.IsEmpty()) UE_LOG(LogFixHim, Warning, TEXT("Invalid gesture rig for %s"), *Def.Id);
				GetMesh()->PlayAnimation(Idle, true);
				// Desync hunks so they don't breathe in unison.
				GetMesh()->SetPosition(FMath::FRandRange(0.f, Idle->GetPlayLength()), false);
			}
			else
			{
				GetMesh()->SetAnimInstanceClass(nullptr);
				UE_LOG(LogFixHim, Warning, TEXT("Hunk '%s': no idle animation ('%s'); he'll hold his rest pose."), *Def.Id, *Def.Idle);
			}
			if (Def.bExpressions)
			{
				Face = MakeShared<FFixHimFace>();
				if (!Face->Load(Def, *GetMesh()))
				{
					UE_LOG(LogFixHim, Warning, TEXT("%s: could not load expression track, using idle only"), *Def.Id);
					Face.Reset();
				}
			}
			SetActorScale3D(FVector(BaseScale));
			SetForm(0.f, Enter);
			SetupPortraitMesh();
			PreloadTextures();
			return;
		}
		UE_LOG(LogFixHim, Warning, TEXT("Hunk '%s': mesh '%s' not found, falling back to the mannequin."), *Def.Id, *Def.Mesh);
	}

	FixHim::Assets::FOutfit Outfit;
	Outfit.Skin = Def.Skin;
	Outfit.Shirt = Def.Shirt;
	Outfit.Pants = Def.Pants;
	Outfit.Shoes = Def.Shoes;
	Outfit.Pattern = Def.Pattern;
	FixHim::Assets::ApplyOutfit(GetMesh(), Outfit);

	// Props are placed against the reference pose, then glued to their bone so they follow the idle animation.
	SetActorScale3D(FVector(BaseScale));
	FixHim::Assets::AddEyes(this);
	for (const FHunkProp& Prop : Def.Props)
	{
		FixHim::Assets::AddBodyProp(this, Prop.Shape, Prop.Location, Prop.Scale, Prop.Color, Prop.Socket, Prop.Rotation, Prop.Emissive);
	}

	SetActorScale3D(FVector(BaseScale));
	SetForm(0.f, Enter);
	SetupPortraitMesh();
	PreloadTextures();
}

void AFixHimHunk::PreloadTextures()
{
	// Warm up while the character is still hidden, including materials on fallback outfit props.
	TArray<UTexture*> Textures;
	TInlineComponentArray<UMeshComponent*> Meshes(this);
	for (UMeshComponent* Mesh : Meshes)
	{
		for (UMaterialInterface* Material : Mesh->GetMaterials())
		{
			if (!Material)
			{
				continue;
			}
			TArray<UTexture*> UsedTextures;
			Material->GetUsedTextures(UsedTextures);
			for (UTexture* Texture : UsedTextures)
			{
				if (Texture)
				{
					Textures.AddUnique(Texture);
				}
			}
		}
	}
	// Loaded objects may still have asynchronous texture builds pending in the editor.
#if WITH_EDITOR
	FTextureCompilingManager::Get().FinishCompilation(Textures);
#endif
	for (UTexture* Texture : Textures)
	{
		Texture->SetForceMipLevelsToBeResident(30.f);
	}
	for (UTexture* Texture : Textures)
	{
		Texture->WaitForStreaming();
	}
}

void AFixHimHunk::SetPresentImmediate(bool bVisible)
{
	bPresent = bVisible;
	PopAnim = EPopAnim::None;
	if (!bVisible)
	{
		StopExpressions();
		if (IdleTickOption)
		{
			GetMesh()->VisibilityBasedAnimTickOption = *IdleTickOption;
			GetMesh()->SetVisibleInSceneCaptureOnly(false);
		}
		SetActorHiddenInGame(true);
		GetWorldTimerManager().ClearTimer(StillTimer);
	}
	SetActorEnableCollision(bVisible);
	SetActorScale3D(FVector(BaseScale));
	SetForm(bVisible ? 1.f : 0.f, Enter);
	SetActorHiddenInGame(!bVisible);
}

float AFixHimHunk::ArrivalSeconds() const
{
	const auto* Body = Cast<UFixHimGesture>(GetMesh()->GetAnimInstance());
	return Body && Body->Arrive ? FEncounterGesture::ArrivalTime : AppearDelay + AppearGrowSeconds;
}

bool AFixHimHunk::HasDeparture() const
{
	const auto* Body = Cast<UFixHimGesture>(GetMesh()->GetAnimInstance());
	return Body && (Body->bWiringQuiet ? Body->Farewell : Body->Depart);
}

void AFixHimHunk::Appear(const FVector& From, bool bRepaired)
{
	if (bPresent && PopAnim != EPopAnim::Pop)
	{
		return;
	}
	// Hidden characters can have their mips evicted between visits. Finish reloading before
	// starting the dissolve, sound, portrait timer, or the caller's encounter timer.
	PreloadTextures();
	bPresent = true;
	PopAnim = EPopAnim::Appear;
	PopTime = 0.f;
	Fixture = From;
	auto* Body = Cast<UFixHimGesture>(GetMesh()->GetAnimInstance());
	if (Body)
	{
		Body->bWiringQuiet = bRepaired;
		if (Body->Arrive)
		{
			// Evaluate the airborne pose before the first pixels of the reveal.
			GetMesh()->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
			Body->Encounter.Start(FEncounterGesture::EClip::Arrive, FEncounterGesture::Lead);
			if (Face)
			{
				Face->BeginArrival(*GetMesh(), Body->Encounter);
				// SetMorphTarget writes the curves. Evaluate them now, while
				// hidden, so a visit that starts after the mesh tick still
				// sends weighted morphs with its first render proxy.
				GetMesh()->RefreshBoneTransforms();
				PortraitMesh->UpdateFollowerComponent();
			}
		}
	}
	SetActorHiddenInGame(true);
	SetActorEnableCollision(true);
	SetActorScale3D(FVector(BaseScale));
	SetForm(0.f, Enter);
	if (Body && Body->Arrive)
	{
		// Create the render proxy before it is allowed in the main view.
		// Otherwise a cold first visit can expose one frame of fallback material.
		GetMesh()->SetVisibleInSceneCaptureOnly(true);
		SetActorHiddenInGame(false);
	}
	if (!Body || !Body->bWiringQuiet) PlayEntranceFx(Body && Body->Arrive ? From : GetActorLocation(), true);

	if (!bHasStill)
	{
		// The dialogue avatar is a still of this first appearance: once he has grown in and settled, capture it once.
		GetWorldTimerManager().SetTimer(StillTimer, FTimerDelegate::CreateWeakLambda(this, [this]()
			{
				if (!bHasStill)
				{
					CapturePortraitNow(true);
				}
			}), ArrivalSeconds() + 0.1f, false);
	}
}

void AFixHimHunk::ShowExpression(const FDialogueView& View)
{
	// A quick advance can start his last spoken word during the wave.
	if ((!bPresent && PopAnim != EPopAnim::Pop) || View.HunkId != HunkId) return;
	if (Face) Face->Show(View);
	if (auto* Body = Cast<UFixHimGesture>(GetMesh()->GetAnimInstance()))
	{
		using EClip = FEncounterGesture::EClip;
		Body->bWiringQuiet |= View.Sfx.Contains(TEXT("FixComplete"));
		if (Body->Encounter.Clip == EClip::Sleeve && Body->Encounter.Release < 0.f &&
			(View.bIsReturn || View.NodeId != Body->State.Node || View.LineIndex > 1))
		{
			// A fast reader may already be on the spoken apology. Let the
			// hand land back in the current posture without a second pat.
			Body->Encounter.Release = FEncounterGesture::Fade;
		}
		if (!View.bIsReturn && View.Gesture == TEXT("Sleeve") && Body->Sleeve &&
			!Body->bWiringQuiet && !Body->bPlayedSleeve)
		{
			Body->bPlayedSleeve = true;
			Body->Encounter.Start(EClip::Sleeve);
			AFixHimPuffFx::SpawnSleeveFire(*GetMesh(), Body->SleeveFire);
		}
		if (!View.bIsReturn && View.Gesture == TEXT("Farewell") && Body->Farewell && !Body->Encounter.Leaving())
		{
			Body->bWiringQuiet = true;
			// Let the existing lean reach the kiss before he draws back.
			Body->Encounter.Start(EClip::Farewell, View.Sfx.Contains(TEXT("Kiss")) ? 45.f : 0.f);
			Disappear();
		}
		Body->State.Show(View);
		Body->Acting.Show(View);
	}
}

void AFixHimHunk::SetBlush(float Amount, float FadeSeconds)
{
	if (Face && (bPresent || PopAnim == EPopAnim::Pop)) Face->SetBlush(Amount, FadeSeconds);
}

void AFixHimHunk::StopExpressions()
{
	if (Face) Face->Stop(*GetMesh());
	if (auto* Body = Cast<UFixHimGesture>(GetMesh()->GetAnimInstance())) Body->Stop(*GetMesh());
}

void AFixHimHunk::Disappear(bool bBubblePop)
{
	if (!bPresent)
	{
		// A day change can interrupt an animated exit that is already in flight.
		if (!bBubblePop && PopAnim == EPopAnim::Pop) SetPresentImmediate(false);
		return;
	}
	bPresent = false;
	SetActorEnableCollision(false);
	SetPortraitLive(false);
	if (!bBubblePop || IsHidden())
	{
		SetPresentImmediate(false);
		return;
	}
	if (HasDeparture())
	{
		auto* Body = CastChecked<UFixHimGesture>(GetMesh()->GetAnimInstance());
		if (!Body->Encounter.Leaving())
			Body->Encounter.Start(Body->bWiringQuiet ? FEncounterGesture::EClip::Farewell : FEncounterGesture::EClip::Depart);
	}
	else StopExpressions();
	PopAnim = EPopAnim::Pop;
	PopTime = 0.f;
	bLeaveFxPlayed = false;
	LeaveStartForm = FormAlpha;
}

AFixHimHunk::EEntrance AFixHimHunk::ParseEntrance(const FString& Name)
{
	if (Name.Equals(TEXT("sparkle"), ESearchCase::IgnoreCase))
	{
		return EEntrance::Sparkle;
	}
	if (Name.Equals(TEXT("spores"), ESearchCase::IgnoreCase))
	{
		return EEntrance::Spores;
	}
	if (Name.Equals(TEXT("surge"), ESearchCase::IgnoreCase))
	{
		return EEntrance::Surge;
	}
	return EEntrance::Bubble;
}

void AFixHimHunk::SetForm(float Alpha, EEntrance Style)
{
	FormAlpha = Alpha;
	if (FormMIDs.IsEmpty())
	{
		if (!GetMesh())
		{
			return;
		}
		// The static-only section borrows the hair MID during the gesture.
		const int32 Flyaways = GetMesh()->GetMaterialIndex(FGlassesGesture::FlyawaySlot);
		for (int32 i = 0; i < GetMesh()->GetNumMaterials(); ++i)
		{
			if (i == Flyaways) continue;
			if (UMaterialInterface* M = GetMesh()->GetMaterial(i))
			{
				UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(M, this);
				// Set the mask before attaching: the master material defaults to fully visible.
				MID->SetScalarParameterValue(TEXT("Dissolve"), Alpha);
				GetMesh()->SetMaterial(i, MID);
				FormMIDs.Add(MID);
			}
		}
	}
	// The front of the sweep, per style:
	//   Spores  smoky black that darkens him as he forms
	//   Surge   hot electric blue-white with crackling arcs
	//   Sparkle a warm glittering white
	//   Bubble  a soft, glassy bubble-pink shimmer
	FLinearColor Edge;
	float Glow = 0.f, Arcs = 0.f, Dark = 0.f;
	bool bSteady = false;
	switch (Style)
	{
	case EEntrance::Spores:
		Edge = FLinearColor(0.01f, 0.014f, 0.01f);
		Dark = 1.f;
		break;
	case EEntrance::Surge:
		Edge = FMath::Lerp(GlowColor, FLinearColor(0.45f, 0.8f, 1.f), 0.6f);
		if (const auto* Body = Cast<UFixHimGesture>(GetMesh()->GetAnimInstance()); Body && Body->ActiveClip())
		{
			bSteady = Body->bWiringQuiet;
			Glow = bSteady ? 0.f : 4.f;
			Arcs = bSteady ? 0.f : 1.2f;
		}
		else
		{
			Glow = 14.f;
			Arcs = 6.f;
		}
		break;
	case EEntrance::Sparkle:
		Edge = FMath::Lerp(GlowColor, FLinearColor(1.f, 0.95f, 0.8f), 0.55f);
		Glow = 9.f;
		break;
	default:
		Edge = FMath::Lerp(FMath::Lerp(GlowColor, FLinearColor::White, 0.45f), FLinearColor(1.f, 0.62f, 0.82f), 0.5f);
		Glow = 5.f;
		break;
	}
	for (UMaterialInstanceDynamic* MID : FormMIDs)
	{
		if (!MID)
		{
			continue;
		}
		MID->SetScalarParameterValue(TEXT("Dissolve"), bSteady ? 1.f : Alpha);
		if (Style == EEntrance::Surge)
			MID->SetScalarParameterValue(TEXT("SteadyFade"), bSteady ? Alpha : 1.f);
		MID->SetScalarParameterValue(TEXT("FormHeight"), 190.f * BaseScale);
		MID->SetVectorParameterValue(TEXT("EdgeColor"), Edge);
		MID->SetScalarParameterValue(TEXT("EdgeGlow"), Glow);
		MID->SetScalarParameterValue(TEXT("ArcAmount"), Arcs);
		MID->SetScalarParameterValue(TEXT("EdgeDark"), Dark);
	}
}

void AFixHimHunk::PlayEntranceFx(const FVector& At, bool bIn)
{
	const UFixHimSfxSubsystem* Sfx = UFixHimSfxSubsystem::Get(this);
	// The cue, falling back to a generic hunk sound if the new one has not been imported.
	const auto Play = [&](const char* Cue, const char* Fallback, float Volume)
	{
		FixHim::SfxAt(this, Sfx && Sfx->Has(Cue) ? FName(Cue) : FName(Fallback), At, Volume, 0.03f);
	};
	switch (bIn ? Enter : Leave)
	{
	case EEntrance::Surge:
		// The fixture owns the sparks during the panel jump.
		if (const auto* Body = Cast<UFixHimGesture>(GetMesh()->GetAnimInstance()); !Body || !Body->ActiveClip())
			AFixHimPuffFx::Spawn(GetWorld(), At, GlowColor, bIn ? EFixHimPuffStyle::SurgeIn : EFixHimPuffStyle::SurgeOut, BaseScale);
		Play(bIn ? "SurgeIn" : "SurgeOut", bIn ? "Zap" : "HunkLeave", 1.f);
		break;
	case EEntrance::Sparkle:
		AFixHimPuffFx::Spawn(GetWorld(), At, GlowColor, bIn ? EFixHimPuffStyle::SparkleIn : EFixHimPuffStyle::SparkleOut, BaseScale);
		if (bIn)
		{
			Play("HunkAppear", "HunkPop", 0.9f);
		}
		else
		{
			Play("SparkleOut", "HunkLeave", 0.9f);
		}
		break;
	case EEntrance::Spores:
		AFixHimPuffFx::Spawn(GetWorld(), At, GlowColor, bIn ? EFixHimPuffStyle::SporesIn : EFixHimPuffStyle::SporesOut, BaseScale);
		Play(bIn ? "SporesIn" : "SporesOut", bIn ? "HunkPop" : "HunkLeave", 1.f);
		break;
	default:
		AFixHimPuffFx::Spawn(GetWorld(), At, GlowColor, bIn ? EFixHimPuffStyle::Appear : EFixHimPuffStyle::BubblePop, bIn ? 1.f : BaseScale);
		Play(bIn ? "HunkAppear" : "BubblePop", bIn ? "HunkPop" : "HunkLeave", bIn ? 0.9f : 1.f);
		break;
	}
}

void AFixHimHunk::SetPortraitLive(bool bLive)
{
	// Not live any more: the avatar is a single still. Only capture here if he never got his first-appearance shot.
	if (bLive && !bHasStill)
	{
		CapturePortraitNow(true);
	}
}

void AFixHimHunk::SetupPortraitMesh()
{
	PortraitMesh->SetSkeletalMesh(GetMesh()->GetSkeletalMeshAsset());
	PortraitMesh->SetLeaderPoseComponent(GetMesh());
	PortraitMesh->EmptyOverrideMaterials();
	const int32 Flyaways = GetMesh()->GetMaterialIndex(FGlassesGesture::FlyawaySlot);
	for (int32 i = 0; i < GetMesh()->GetNumMaterials(); ++i)
	{
		if (i == Flyaways) continue;
		if (UMaterialInterface* Material = GetMesh()->GetMaterial(i))
		{
			// Independent parameters: capturing a fully formed face must never change the world dissolve.
			const UMaterialInstanceDynamic* SourceMID = Cast<UMaterialInstanceDynamic>(Material);
			UMaterialInterface* Parent = SourceMID ? SourceMID->Parent.Get() : Material;
			UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(Parent, this);
			MID->CopyMaterialUniformParameters(Material);
			MID->SetScalarParameterValue(TEXT("Dissolve"), 1.f);
			PortraitMesh->SetMaterial(i, MID);
		}
	}
}

void AFixHimHunk::CapturePortraitNow(bool bAsStill)
{
	if (PortraitCapture && PortraitTarget)
	{
		bHasStill |= bAsStill;
		// The portrait copy is visible only to scene captures. Never set the gameplay mesh's form to 1.
		const bool bWasHidden = IsHidden();
		SetActorHiddenInGame(false);
		GetMesh()->RefreshBoneTransforms();
		PortraitMesh->RefreshBoneTransforms();
		PortraitCapture->CaptureScene();
		SetActorHiddenInGame(bWasHidden);
	}
}

void AFixHimHunk::CaptureKeepsake(UTextureRenderTarget2D* Target)
{
	if (!PortraitCapture || !Target)
	{
		return;
	}
	UTextureRenderTarget2D* SavedTarget = PortraitCapture->TextureTarget;
	const FVector SavedLoc = PortraitCapture->GetRelativeLocation();
	const FRotator SavedRot = PortraitCapture->GetRelativeRotation();
	const float SavedFov = PortraitCapture->FOVAngle;

	PortraitCapture->TextureTarget = Target;
	PortraitCapture->SetRelativeLocation(FVector(230.f, 28.f, 52.f));
	PortraitCapture->SetRelativeRotation(FRotator(-6.f, 187.f, 0.f));
	PortraitCapture->FOVAngle = 44.f;
	CapturePortraitNow();

	PortraitCapture->TextureTarget = SavedTarget;
	PortraitCapture->SetRelativeLocation(SavedLoc);
	PortraitCapture->SetRelativeRotation(SavedRot);
	PortraitCapture->FOVAngle = SavedFov;
}

void AFixHimHunk::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Age += DeltaSeconds;
	auto* Body = Cast<UFixHimGesture>(GetMesh()->GetAnimInstance());
	const bool bActing = bPresent || (Body && Body->Encounter.Leaving());
	if (Body && bActing) Body->Step(*GetMesh(), DeltaSeconds);
	// Hold the opening expression while the capture-only mesh warms up.
	const bool bPreparing = PopAnim == EPopAnim::Appear && Body && Body->Arrive && FormAlpha == 0.f;
	if (Face && bActing && !bPreparing)
	{
		const APlayerController* Player = GetWorld()->GetFirstPlayerController();
		TOptional<FVector> Camera;
		if (Player && Player->PlayerCameraManager)
		{
			const FVector PlayerEye = Player->PlayerCameraManager->GetCameraLocation();
			Camera = Body ? Body->Acting.GazeTarget(*GetMesh(), PlayerEye, Body->State.Weight) : PlayerEye;
		}
		const auto* Voice = UFixHimVoiceSubsystem::Get(this);
		Face->Tick(*GetMesh(), DeltaSeconds, Camera, Body ? &Body->State : nullptr,
			Voice ? Voice->PlaybackSeconds(Face->VoiceKey()) : TOptional<float>(), Body ? &Body->Encounter : nullptr);
	}

	if (PopAnim != EPopAnim::None && Body && Body->ActiveClip())
	{
		// The body travels first. Only the frames at the panel use the mask.
		const auto& Motion = Body->Encounter;
		if (PopAnim == EPopAnim::Appear)
		{
			const float Form = FMath::SmoothStep(0.f, 10.f, Motion.Frame);
			if (FormAlpha == 0.f && Form > 0.f) GetMesh()->SetVisibleInSceneCaptureOnly(false);
			if (FormAlpha != Form) SetForm(Form, Enter);
			if (Motion.Frame >= FEncounterGesture::End)
			{
				PopAnim = EPopAnim::None;
				Body->Encounter = {};
				if (IdleTickOption) GetMesh()->VisibilityBasedAnimTickOption = *IdleTickOption;
			}
			return;
		}
		const bool bSoft = Motion.Clip == FEncounterGesture::EClip::Farewell;
		if (!bLeaveFxPlayed && !bSoft && Motion.Frame >= 44.f)
		{
			bLeaveFxPlayed = true;
			PlayEntranceFx(Fixture, false);
		}
		const float Form = LeaveStartForm * (1.f - FMath::SmoothStep(bSoft ? 32.f : 50.f, 62.f, Motion.Frame));
		if (FormAlpha != Form) SetForm(Form, Leave);
		if (Motion.Frame >= FEncounterGesture::End) SetPresentImmediate(false);
		return;
	}
	if (PopAnim == EPopAnim::Appear)
	{
		// Built in place by the transition shader (no scaling): the front sweeps from his feet to his head.
		PopTime += DeltaSeconds;
		const float T = (PopTime - AppearDelay) / InSeconds(static_cast<int32>(Enter));
		// Update the mask before exposing the mesh to the main view.
		SetForm(FMath::Clamp(T, 0.f, 1.f), Enter);
		if (T > 0.f && IsHidden())
		{
			SetActorHiddenInGame(false);
		}
		if (T >= 1.f)
		{
			PopAnim = EPopAnim::None;
			SetForm(1.f, Enter);
		}
	}
	else if (PopAnim == EPopAnim::Pop)
	{
		// Taken apart in place: the effect starts at once and the shader removes him from the head down.
		PopTime += DeltaSeconds;
		if (!bLeaveFxPlayed)
		{
			bLeaveFxPlayed = true;
			PlayEntranceFx(GetActorLocation(), false);
		}
		const float U = FMath::Clamp(PopTime / OutSeconds(static_cast<int32>(Leave)), 0.f, 1.f);
		SetForm(LeaveStartForm * (1.f - U), Leave);
		if (U >= 1.f)
		{
			SetPresentImmediate(false);
		}
	}
}
