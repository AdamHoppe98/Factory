# CLAUDE.md – Survivor

A small 2D survivor-like roguelite in Unity, built by the factory. Monsters spawn at the edges of the screen, the player's gun fires at them by itself, and the player only moves and dodges. Adam tests it by pressing Play in Unity.

## The agent can't run Unity
There is no Unity Editor in the agent's container, so nothing checks the Unity code for you. Keep Unity code thin, put the logic where it can be tested, and read your Unity code again carefully before you commit.

## Layout
- `Assets/Scripts/Core/`: game logic in plain C# (assembly `Survivor.Core`, with no engine references). Rules, numbers, spawning, targeting, health and score go here. **No `using UnityEngine`.** Use your own small types (for example a `Vec2` struct) instead of Unity's.
- `Assets/Scripts/Game/`: MonoBehaviours (assembly `Survivor.Game`, which references Core and `Unity.InputSystem`). They read input, move objects and draw, and ask Core what to do.
- `Tests/`: NUnit tests for Core. `Survivor.Tests.csproj` compiles every file in `Assets/Scripts/Core/` directly. Run `dotnet test Tests` from this folder. The runner runs the same command.
- `Assets/Scenes/SampleScene.unity`: the only scene. Its `Bootstrap` object has `Game/Bootstrap.cs`, the entry point.

## Art
- **Player:** `Assets/Resources/Sprites/Player.png`, loaded with `Resources.Load<Texture2D>("Sprites/Player")`. It is an even grid of **12 columns × 4 rows, 192 × 136 px per cell** (2304 × 544 px).
  - Columns 0–3: idle. 4–7: walk. 8–11: shoot. Each animation has 4 frames.
  - Rows, **top to bottom** in the image: down, left, right, up. Unity's texture y runs from the bottom, so the rect for row `r` starts at `y = (3 - r) * 136`.
  - In every cell the head is centered and the feet are 4 px above the cell's bottom. Use pivot `(0.5, 4f / 136f)` in `Sprite.Create`, so the feet are at the object's position. 100 pixels per unit makes the character about 1.1 units tall.
  - Import settings: Point filter, no compression, no mipmaps.
- **Monsters:** `Assets/Resources/Sprites/Monsters.png`, loaded with `Resources.Load<Texture2D>("Sprites/Monsters")`. The same kind of grid: **12 columns × 4 rows, 160 × 112 px per cell** (1920 × 448 px).
  - Columns 0–3: idle. 4–7: walk. 8–11: attack. Each animation has 4 frames.
  - Rows, **top to bottom**: slime, goblin, skeleton, bat (one monster type per row). Row `r` starts at `y = (3 - r) * 112`.
  - Every monster **faces right**. Flip it (`SpriteRenderer.flipX`) when it moves left.
  - Pivot `(0.5, 4f / 112f)`: the feet (or the bottom of the slime or bat) are 4 px above the cell's bottom. Same import settings as the player.
- **Effects:** `Assets/Resources/Sprites/Effects.png`, loaded with `Resources.Load<Texture2D>("Sprites/Effects")`. **8 columns × 4 rows, 200 × 176 px per cell** (1600 × 704 px). Rows don't all use 8 frames:
  - Row 0: bullet, 6 frames, a flying shot that **points right** (rotate it to its direction).
  - Row 1: muzzle flash, 4 frames, points right.
  - Row 2: impact (bullet hits a monster), 6 frames.
  - Row 3: explosion, 8 frames.
  - Rows top to bottom, so row `r` starts at `y = (3 - r) * 176`. Every effect is centered in its cell: pivot `(0.5, 0.5)`. Same import settings as the player.
- **Burst ability:** `Assets/Resources/Sprites/Burst.png`, loaded with `Resources.Load<Texture2D>("Sprites/Burst")`. **6 columns × 2 rows, 432 × 432 px per cell** (2592 × 864 px), 12 frames in reading order (row 0 left to right, then row 1). A ring of bullets grows out from the player and fades.
  - **The player is drawn in every frame** (facing right, gun out), centered in the cell: pivot `(0.5, 0.5)` puts the player on the object's position. Hide the normal player sprite while it plays.
  - Row `r` starts at `y = (1 - r) * 432`. Same import settings as the player.
- `images/` (outside `Assets/`, so Unity ignores it) has Adam's source sheets and `make_sheet.py`, which made the grids. Don't change them.
- Put the frame math (which cell holds frame N of animation A in direction D) in Core, where it can be tested.

## Rules
1. **Build everything in code**, starting from `Bootstrap`. Never edit scene, prefab, `.asset` or `ProjectSettings/` files, and don't add packages. Use the art under `Assets/Resources/` (see Art). For anything without art (enemies, bullets, until Adam adds images), make sprites in code: for example a white `Texture2D` and `Sprite.Create`, tinted with a color. Don't create or change image files.
2. **C# 9 only** (Unity 6 compiles C# 9; the test project enforces it). No file-scoped namespaces, `record`, `init` or global usings.
3. **Input:** the project uses the new Input System only. Use `Keyboard.current` and `Gamepad.current` (`UnityEngine.InputSystem`), never `Input.GetAxis` or `Input.GetKey`, which throw an error at runtime.
4. **2D:** an orthographic camera, `Rigidbody2D`/`Collider2D` if you need physics, and the scene's 2D URP renderer.
5. **Every new file and folder under `Assets/` needs a `.meta` file** with a new random GUID (`python3 -c 'import uuid; print(uuid.uuid4().hex)'`). Copy the format of an existing `.meta`: `MonoImporter` for `.cs`, `folderAsset: yes` with `DefaultImporter` for folders, `AssemblyDefinitionImporter` for `.asmdef`. When you delete or move a file, do the same to its `.meta`. The runner fails the run on a missing, orphaned or duplicate one.
6. **Test the Core logic** with NUnit in `Tests/`, one test class per Core class. Name the files `*Tests.cs`.
7. Add a short line to this file's "Game so far" list when you add a feature.

## Game so far
- Empty scene. `Bootstrap` logs "Survivor started".
- `Bootstrap` adds `Game/GameController.cs`, which builds everything in code: ortho camera following the player, tiled ground, player (WASD/arrows, idle/walk by facing), a monster every 2 s at the screen edge (random type, walk animation, flipped when moving left) walking at the player, and a gun that fires every 1.5 s at the nearest monster; a bullet hit removes the monster. No score yet.
- Core helpers: `Vec2`, `SpriteGrid` (frame math), `FacingMath`, `Targeting`, `Cooldown`, `SpawnMath`, `EffectGrid` (effect frames, angle).
- Shots use `Effects.png`: looping rotated bullet, muzzle flash on fire, impact where a bullet hits, explosion where a monster dies; one-shot effects remove themselves.
- Player has 100 HP (`Core/Health`), shown top-left as "HP: N". Monsters within 2 units stop, play the attack animation and deal 10 damage per second each. At 0 HP the game stops and shows GAME OVER.
- Burst ability on Space (`Core/BurstAbility`): 3 waves in 1.5 s using `Burst.png`, each wave hits monsters within 3 units (50 damage, monsters die from any hit), 10 s cooldown starting when it ends. Player moves and the gun keeps firing meanwhile. Start/end are logged.
