# Real recordings

## Current active library (version 2)

Only files explicitly listed with SHA256 in library.json are loaded by realtime playback and video export. All former field_bang_*, field_crackle_* and field_decay_* excerpts from the crowd-containing street recording are retired and recoverably isolated in work/audio-opening-backup/retired. The old source/Fireworks.ogg and old manifest.json are retired too. No crowd or ambient track is played separately, and glob loading of arbitrary WAV files is disabled.

Replacement sources (CC0-1.0; public high-quality previews, decoded to 48kHz PCM16 stereo):

- soundmary, "fireworks exploding 1.wav": https://freesound.org/people/soundmary/sounds/117616/ — close-up real fireworks; selected explosion, fizz and recorded decay excerpts.
- Rudmer_Rotteveel, "Whistle and Explosion Single_Firework": https://freesound.org/people/Rudmer_Rotteveel/sounds/336008/ — an isolated rocket excerpt recorded with Tascam DR-05; selected explosion tail, not the original long crowd recording.
- craigsmith, "S18-15 Large fireworks with exploding rockets.wav": https://freesound.org/people/craigsmith/sounds/675774/ — archival real fireworks sound elements; selected individual attacks and decay portions.
- craigsmith, "S18-16 Fireworks; roman candle.wav": https://freesound.org/people/craigsmith/sounds/675778/ — archival real roman-candle pops.
- craigsmith, "S34-23 Fireworks launching swooshes.wav": https://freesound.org/people/craigsmith/sounds/675780/ — archival launch swooshes.
- craigsmith, "S18-15a Fireworks rocket launching.wav": https://freesound.org/people/craigsmith/sounds/675773/ — retained source, newly trimmed launch excerpt.

CC0 license: https://creativecommons.org/publicdomain/zero/1.0/ . The archival recordings come from the Sunset Editorial/USC Cinema sound-effects collection; the author warns that analog copies may retain noise. Source URLs and original public previews are preserved under source_clean; exact crop offsets, processing and hashes are in library.json. Only selection, gain and very short edge fades are applied: no synthetic audio, source separation, transient filtering or artificial echo generation. Conversion to 48kHz does not increase source bandwidth.

Offline QA uses YAMNet audio-event tagging on the chosen clips and final mix to screen speech, cheering, screaming, crowd and applause. Automated scores alone do not prove absence. The user subsequently listened to the 21.415-second concatenation of all 11 exact active clips and explicitly answered "未听到人声" (no voices heard). library.json records that human review, scoped to the current SHA256-identified clips. It does not cover retired recordings or previously exported videos. Rebuilding different clip bytes invalidates the review. The classifier is an internal QA tool, not a runtime dependency.

## Micro-crackling excerpts (current incremental update)

The runtime additionally selects 16 distinct 180 ms attack windows from the two
existing SHA256-approved real `crackle` recordings. No new recording was fetched.
Each excerpt retains its source asset path, zero-based start sample and frame
count in audio event logs. Two-millisecond attack and ten-millisecond release
fades avoid crop clicks. Existing small pitch variations and spatial mixing are
applied afterwards. These excerpts inherit the source CC0 license and are not
synthetic explosions. The previous human review covers the exact original clips;
it is not a new listening approval of this update's final mix.

## Historical source notice (not active)

Source: https://commons.wikimedia.org/wiki/File:Fireworks.ogg

Author: Stephan, "Silvester Fireworks from the Street 02 - Cool Stuff", 5 January 2008. Original from pdsounds.org. The Commons file page identifies the recording as released into the public domain by the author (PD-author). Original SHA1: 7561ee4d079ea588141e36854e8c586920e8afa0.

This is a field recording with rockets, screamers, crackers and minor crowd cheering. See manifest.json for 9 edited excerpts and exact source offsets. No synthetic explosion substitutes are used. Resampling to 48 kHz does not improve source bandwidth. The echo excerpts contain field ambience and possibly other fireworks; they are not isolated studio impulse responses.

Launch: "S18-15a Fireworks rocket launching.wav", craigsmith / USC Cinema archival optical and magnetic recordings, https://freesound.org/people/craigsmith/sounds/675773/ — CC0 https://creativecommons.org/publicdomain/zero/1.0/ . Public high-quality MP3 preview downloaded from https://cdn.freesound.org/previews/675/675773_2524442-hq.mp3 and decoded to PCM16 48 kHz stereo; see launch/source.json. This is an archival sound recording, with possible tape noise. No synthetic launch substitute is used. The original full-resolution WAV requires Freesound sign-in and is not bundled.
