# CLAUDE.md – Survivor

A small 2D survivor-like roguelite in Unity, built by the factory. Monsters spawn at the edges of the screen, the player's gun fires at them by itself, and the player only moves and dodges. Adam tests it by pressing Play in Unity.

## The agent can't run Unity
There is no Unity Editor in the agent's container, so nothing checks the Unity code for you. Keep Unity code thin, put the logic where it can be tested, and read your Unity code again carefully before you commit.

## Layout
- `Assets/Scripts/Core/`: game logic in plain C# (assembly `Survivor.Core`, with no engine references). Rules, numbers, spawning, targeting, health and score go here. **No `using UnityEngine`.** Use your own small types (for example a `Vec2` struct) instead of Unity's.
- `Assets/Scripts/Game/`: MonoBehaviours (assembly `Survivor.Game`, which references Core and `Unity.InputSystem`). They read input, move objects and draw, and ask Core what to do.
- `Tests/`: NUnit tests for Core. `Survivor.Tests.csproj` compiles every file in `Assets/Scripts/Core/` directly. Run `dotnet test Tests` from this folder. The runner runs the same command.
- `Assets/Scenes/SampleScene.unity`: the only scene. Its `Bootstrap` object has `Game/Bootstrap.cs`, the entry point.

## Rules
1. **Build everything in code**, starting from `Bootstrap`. Never edit scene, prefab, `.asset` or `ProjectSettings/` files, and don't add packages. Make sprites in code (for example a white `Texture2D` and `Sprite.Create`, tinted with a color). There are no image files.
2. **C# 9 only** (Unity 6 compiles C# 9; the test project enforces it). No file-scoped namespaces, `record`, `init` or global usings.
3. **Input:** the project uses the new Input System only. Use `Keyboard.current` and `Gamepad.current` (`UnityEngine.InputSystem`), never `Input.GetAxis` or `Input.GetKey`, which throw an error at runtime.
4. **2D:** an orthographic camera, `Rigidbody2D`/`Collider2D` if you need physics, and the scene's 2D URP renderer.
5. **Every new file and folder under `Assets/` needs a `.meta` file** with a new random GUID (`python3 -c 'import uuid; print(uuid.uuid4().hex)'`). Copy the format of an existing `.meta`: `MonoImporter` for `.cs`, `folderAsset: yes` with `DefaultImporter` for folders, `AssemblyDefinitionImporter` for `.asmdef`. When you delete or move a file, do the same to its `.meta`. The runner fails the run on a missing, orphaned or duplicate one.
6. **Test the Core logic** with NUnit in `Tests/`, one test class per Core class. Name the files `*Tests.cs`.
7. Add a short line to this file's "Game so far" list when you add a feature.

## Game so far
- Empty scene. `Bootstrap` logs "Survivor started".
