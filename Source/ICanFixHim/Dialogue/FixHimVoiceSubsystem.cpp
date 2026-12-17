// I Can Fix Him - AI Game Jam 2026

#include "Dialogue/FixHimVoiceSubsystem.h"
#include "Dialogue/FixHimDialogueSubsystem.h"
#include "ICanFixHim.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "Components/AudioComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/App.h"
#include "Sound/SoundWave.h"

namespace
{
	const TCHAR* VoiceRoot = TEXT("/Game/ICanFixHim/Audio/VO");

	FAutoConsoleCommandWithWorld GReindexVoice(
		TEXT("FixHim.ReloadVoice"),
		TEXT("Rescan /Game/ICanFixHim/Audio/VO for voice-over clips."),
		FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* World)
		{
			if (UFixHimVoiceSubsystem* Voice = UFixHimVoiceSubsystem::Get(World))
			{
				Voice->RebuildIndex();
			}
		}));
}

UFixHimVoiceSubsystem* UFixHimVoiceSubsystem::Get(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	const UGameInstance* GI = World ? World->GetGameInstance() : nullptr;
	return GI ? GI->GetSubsystem<UFixHimVoiceSubsystem>() : nullptr;
}

void UFixHimVoiceSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	UFixHimDialogueSubsystem* Dialogue = Collection.InitializeDependency<UFixHimDialogueSubsystem>();
	Super::Initialize(Collection);

	RebuildIndex();
	if (Dialogue)
	{
		ViewHandle = Dialogue->OnView.AddUObject(this, &UFixHimVoiceSubsystem::HandleView);
		EndHandle = Dialogue->OnConversationEnded.AddUObject(this, &UFixHimVoiceSubsystem::HandleEnded);
		AbortHandle = Dialogue->OnConversationAborted.AddWeakLambda(this, [this]() { Stop(); });
	}
}

void UFixHimVoiceSubsystem::Deinitialize()
{
	if (UFixHimDialogueSubsystem* Dialogue = GetGameInstance()->GetSubsystem<UFixHimDialogueSubsystem>())
	{
		Dialogue->OnView.Remove(ViewHandle);
		Dialogue->OnConversationEnded.Remove(EndHandle);
		Dialogue->OnConversationAborted.Remove(AbortHandle);
	}
	Stop(0.f);
	Super::Deinitialize();
}

FString UFixHimVoiceSubsystem::MakeKey(const FString& ScriptId, const FString& NodeId, int32 LineIndex)
{
	return FString::Printf(TEXT("VO_%s_%s_%d"), *ScriptId, *NodeId, LineIndex);
}

void UFixHimVoiceSubsystem::RebuildIndex()
{
	Index.Reset();
	IAssetRegistry& Registry = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(TEXT("AssetRegistry")).Get();
#if WITH_EDITOR
	// In the editor the background scan may not have reached the folder yet.
	Registry.ScanPathsSynchronous({ VoiceRoot }, /*bForceRescan*/ false);
#endif
	FARFilter Filter;
	Filter.PackagePaths.Add(VoiceRoot);
	Filter.bRecursivePaths = true;
	Filter.ClassPaths.Add(USoundWave::StaticClass()->GetClassPathName());
	TArray<FAssetData> Assets;
	Registry.GetAssets(Filter, Assets);
	for (const FAssetData& Asset : Assets)
	{
		Index.Add(Asset.AssetName.ToString(), Asset.GetSoftObjectPath());
	}
	UE_LOG(LogFixHim, Log, TEXT("Voice: %d voice-over clips indexed under %s"), Index.Num(), VoiceRoot);
}

bool UFixHimVoiceSubsystem::HasLine(const FString& ScriptId, const FString& NodeId, int32 LineIndex) const
{
	return Index.Contains(MakeKey(ScriptId, NodeId, LineIndex));
}

bool UFixHimVoiceSubsystem::IsPlaying() const
{
	const UAudioComponent* Comp = Playing.Get();
	return Comp && Comp->IsPlaying();
}

TOptional<float> UFixHimVoiceSubsystem::PlaybackSeconds(const FString& Key) const
{
	if (Key != PlayingKey || !IsPlaying()) return {};
	const float Seconds = float(FApp::GetCurrentTime() - PlaybackOrigin);
	// A single slow render frame can exceed the timeout before the first
	// audio update. Give the mixer a chance to report before falling back.
	const bool bTimedOut = Seconds >= .25f && GFrameCounter - PlayFrame >= 4;
	return bMixerStarted || bTimedOut ? Seconds : 0.f;
}

void UFixHimVoiceSubsystem::Stop(float FadeSeconds)
{
	if (UAudioComponent* Comp = Playing.Get())
	{
		if (FadeSeconds > 0.f && Comp->IsPlaying())
		{
			Comp->FadeOut(FadeSeconds, 0.f);
		}
		else
		{
			Comp->Stop();
		}
	}
	Playing.Reset();
	PlayingKey.Reset();
}

void UFixHimVoiceSubsystem::HandleView(const FDialogueView& View)
{
	const FString Key = MakeKey(View.HunkId, View.NodeId, View.LineIndex);
	// The same line can be re-broadcast (e.g. after a stat change); don't restart it.
	if (Key == PlayingKey && !View.bIsReturn)
	{
		return;
	}
	Stop();
	if (View.bIsReturn)
	{
		// Back from an aside or hypertext tangent to a line the player already heard (or clicked through):
		// don't restart it from the top. Remember the key so a re-broadcast stays quiet too.
		PlayingKey = Key;
		return;
	}

	const FSoftObjectPath* Path = Index.Find(Key);
	USoundBase* Sound = Path ? Cast<USoundBase>(Path->TryLoad()) : nullptr;
	UWorld* World = GetGameInstance() ? GetGameInstance()->GetWorld() : nullptr;
	if (!Sound || !World)
	{
		return;
	}
	if (UAudioComponent* Comp = UGameplayStatics::CreateSound2D(World, Sound, 1.f, 1.f, 0.f, nullptr, /*bPersistAcrossLevelTransition*/ false, /*bAutoDestroy*/ true))
	{
		Comp->bIsUISound = true; // keeps talking while the game is paused
		Playing = Comp;
		PlayingKey = Key;
		// UI audio follows the application clock even when gameplay is paused. Use a
		// real-time fallback on devices without playback percentage callbacks.
		PlayFrame = GFrameCounter;
		bMixerStarted = false;
		PlaybackOrigin = FApp::GetCurrentTime();
		Comp->OnAudioPlaybackPercentNative.AddWeakLambda(this,
			[this](const UAudioComponent* Source, const USoundWave* Wave, float Percent)
			{
				// Ignore outgoing fades and the initial 100% sent by unready sources.
				if (Source != Playing.Get() || !Wave || !(Percent > 0.f && Percent < 1.f)) return;
				// A reused source can report the previous clip's cursor for a frame.
				// This line plays at 1x. Allow a few mixer blocks of scheduling jitter.
				const double Now = FApp::GetCurrentTime();
				const float Position = Percent * Wave->Duration;
				if (Position > Now - PlaybackOrigin + .1) return;
				bMixerStarted = true;
				PlaybackOrigin = Now - Position;
			});
		Comp->Play();
	}
}

void UFixHimVoiceSubsystem::HandleEnded(const FString& HunkId, const FString& EndingId)
{
	// The player clicked past the last line.
	Stop();
}
