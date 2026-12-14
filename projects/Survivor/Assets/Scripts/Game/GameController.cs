using System.Collections.Generic;
using Survivor.Core;
using UnityEngine;
using UnityEngine.InputSystem;

namespace Survivor.Game
{
    // Builds the camera, ground, player, bullets and monsters in code and runs them.
    // Rules and math (frames, facing, targeting, spawn points, timers) live in Survivor.Core.
    public class GameController : MonoBehaviour
    {
        const float PlayerSpeed = 3.5f;
        const float MonsterSpeed = 1.2f;
        const float BulletSpeed = 9f;
        const float BulletLife = 3f;
        const float BulletHitRadius = 0.4f;
        const float FireInterval = 0.75f;
        const float SpawnInterval = 0.75f;
        const float CameraSize = 5f;
        const float EffectScale = 0.5f;
        const float MuzzleDistance = 0.4f; // flash sits this far from the player toward the target
        const float AttackRange = 2f; // monsters stop and attack within this distance of the player
        const float AttackInterval = 1f;
        const int AttackDamage = 10;
        const int PlayerMaxHp = 100;
        const float BodyHeight = 0.5f; // aim at the middle of a sprite, not the feet

        class Monster
        {
            public GameObject Go;
            public SpriteRenderer Renderer;
            public int Row;
            public Cooldown Attack = new Cooldown(AttackInterval);
            public float AttackClock; // time since the monster started attacking
            public bool Attacking;
        }

        // A one-shot effect (muzzle flash, impact, explosion) that removes itself when done.
        class Fx
        {
            public GameObject Go;
            public SpriteRenderer Renderer;
            public Effect Kind;
            public float Age;
        }

        class Bullet
        {
            public GameObject Go;
            public SpriteRenderer Renderer;
            public float Age;
            public Vec2 Dir;
            public float Life = BulletLife;
        }

        Camera _cam;
        Sprite[,] _playerSprites;
        Sprite[,] _monsterSprites;
        Sprite[,] _effectSprites; // [effect row, frame]
        Sprite[] _burstSprites; // 12 frames, reading order
        readonly BurstAbility _burst = new BurstAbility();
        SpriteRenderer _burstRenderer;

        GameObject _player;
        SpriteRenderer _playerRenderer;
        Facing _facing = Facing.Down;

        readonly List<Monster> _monsters = new List<Monster>();
        readonly List<Bullet> _bullets = new List<Bullet>();
        readonly List<Fx> _fx = new List<Fx>();
        readonly Cooldown _fire = new Cooldown(FireInterval);
        readonly Cooldown _spawn = new Cooldown(SpawnInterval);
        readonly Health _hp = new Health(PlayerMaxHp);
        float _clock;

        void Start()
        {
            _effectSprites = LoadEffects();
            _playerSprites = LoadGrid("Sprites/Player", 192, 136);
            _monsterSprites = LoadGrid("Sprites/Monsters", 160, 112);
            _burstSprites = LoadBurst();
            SetupCamera();
            SetupGround();

            _player = new GameObject("Player");
            _playerRenderer = _player.AddComponent<SpriteRenderer>();
            _playerRenderer.sortingOrder = 20;

            var burstGo = new GameObject("Burst");
            burstGo.transform.SetParent(_player.transform, false);
            burstGo.transform.localPosition = new Vector3(0, BodyHeight, 0);
            _burstRenderer = burstGo.AddComponent<SpriteRenderer>();
            _burstRenderer.sortingOrder = 21;
            _burstRenderer.enabled = false;
        }

        // Cuts the burst sheet (6 x 2 cells of 432 px) into 12 centered sprites in reading order.
        static Sprite[] LoadBurst()
        {
            const int cell = 432;
            var tex = Resources.Load<Texture2D>("Sprites/Burst");
            if (tex == null)
            {
                Debug.LogError("Missing sprite sheet: Sprites/Burst");
                return null;
            }
            tex.filterMode = FilterMode.Point;
            var sprites = new Sprite[BurstAbility.Frames];
            for (int f = 0; f < sprites.Length; f++)
            {
                var rect = new Rect(BurstAbility.Column(f) * cell, BurstAbility.PixelY(BurstAbility.RowFromTop(f), cell), cell, cell);
                sprites[f] = Sprite.Create(tex, rect, new Vector2(0.5f, 0.5f), 100f);
            }
            return sprites;
        }

        void UpdateBurst(float dt)
        {
            var kb = Keyboard.current;
            if (kb != null && kb.spaceKey.wasPressedThisFrame && _burst.TryStart())
                Debug.Log("Burst started at " + _clock.ToString("F2") + " s");

            int waves = _burst.Tick(dt);
            for (int w = 0; w < waves; w++) BurstWave();

            // The burst sprite includes the player, so hide the normal player sprite while it plays.
            bool showBurst = _burst.IsActive && _burstSprites != null;
            _burstRenderer.enabled = showBurst;
            _playerRenderer.enabled = !showBurst;
            if (showBurst) _burstRenderer.sprite = _burstSprites[_burst.Frame()];

            if (_burst.JustFinished)
                Debug.Log("Burst ended at " + _clock.ToString("F2") + " s, cooldown " + BurstAbility.CooldownSeconds + " s");
        }

        // One wave hits every monster in the ring. Monsters die from any hit, so the 50 damage always kills.
        void BurstWave()
        {
            var origin = PlayerPos + new Vec2(0, BodyHeight);
            for (int m = _monsters.Count - 1; m >= 0; m--)
            {
                var center = MonsterCenter(_monsters[m]);
                if (!Targeting.Hit(origin, center, BurstAbility.WaveRadius)) continue;
                SpawnFx(Effect.Explosion, center, 0f);
                Destroy(_monsters[m].Go);
                _monsters.RemoveAt(m);
            }
        }

        // ---- setup ----

        // Cuts the effects sheet (8 x 4 cells of 200 x 176 px) into centered sprites [row from top, frame].
        static Sprite[,] LoadEffects()
        {
            const int w = 200, h = 176;
            var tex = Resources.Load<Texture2D>("Sprites/Effects");
            if (tex == null)
            {
                Debug.LogError("Missing sprite sheet: Sprites/Effects");
                return null;
            }
            tex.filterMode = FilterMode.Point;
            var sprites = new Sprite[EffectGrid.Rows, EffectGrid.Columns];
            for (int r = 0; r < EffectGrid.Rows; r++)
            {
                for (int c = 0; c < EffectGrid.Columns; c++)
                {
                    var rect = new Rect(c * w, (EffectGrid.Rows - 1 - r) * h, w, h);
                    sprites[r, c] = Sprite.Create(tex, rect, new Vector2(0.5f, 0.5f), 100f);
                }
            }
            return sprites;
        }

        Sprite EffectSprite(Effect e, int frame) => _effectSprites[(int)e, frame];

        void SpawnFx(Effect kind, Vec2 pos, float angle)
        {
            var go = new GameObject("Fx " + kind);
            go.transform.position = new Vector3(pos.X, pos.Y, 0);
            go.transform.rotation = Quaternion.Euler(0, 0, angle);
            go.transform.localScale = new Vector3(EffectScale, EffectScale, 1f);
            var sr = go.AddComponent<SpriteRenderer>();
            sr.sortingOrder = 40;
            sr.sprite = EffectSprite(kind, 0);
            _fx.Add(new Fx { Go = go, Renderer = sr, Kind = kind });
        }

        void UpdateFx(float dt)
        {
            for (int i = _fx.Count - 1; i >= 0; i--)
            {
                var fx = _fx[i];
                fx.Age += dt;
                if (EffectGrid.IsFinished(fx.Kind, fx.Age))
                {
                    Destroy(fx.Go);
                    _fx.RemoveAt(i);
                    continue;
                }
                fx.Renderer.sprite = EffectSprite(fx.Kind, EffectGrid.OnceFrame(fx.Kind, fx.Age));
            }
        }

        // Cuts an even 12 x 4 grid into sprites [row from top, column], pivot 4 px above the cell bottom.
        static Sprite[,] LoadGrid(string path, int cellW, int cellH)
        {
            var tex = Resources.Load<Texture2D>(path);
            if (tex == null)
            {
                Debug.LogError("Missing sprite sheet: " + path);
                return null;
            }
            tex.filterMode = FilterMode.Point;
            var sprites = new Sprite[SpriteGrid.Rows, SpriteGrid.Columns];
            for (int r = 0; r < SpriteGrid.Rows; r++)
            {
                for (int c = 0; c < SpriteGrid.Columns; c++)
                {
                    var rect = new Rect(SpriteGrid.PixelX(c, cellW), SpriteGrid.PixelY(r, cellH), cellW, cellH);
                    sprites[r, c] = Sprite.Create(tex, rect, new Vector2(0.5f, 4f / cellH), 100f);
                }
            }
            return sprites;
        }

        void SetupCamera()
        {
            _cam = Camera.main;
            if (_cam == null)
            {
                var go = new GameObject("Main Camera");
                go.tag = "MainCamera";
                _cam = go.AddComponent<Camera>();
            }
            _cam.orthographic = true;
            _cam.orthographicSize = CameraSize;
            _cam.clearFlags = CameraClearFlags.SolidColor;
            _cam.backgroundColor = new Color(0.12f, 0.14f, 0.12f);
            _cam.transform.position = new Vector3(0, 0, -10);
        }

        void SetupGround()
        {
            // Large tiled checkerboard so movement is visible.
            var tex = new Texture2D(2, 2);
            var a = new Color(0.20f, 0.26f, 0.20f);
            var b = new Color(0.17f, 0.22f, 0.17f);
            tex.SetPixels(new[] { a, b, b, a });
            tex.Apply();
            tex.filterMode = FilterMode.Point;
            var sprite = Sprite.Create(tex, new Rect(0, 0, 2, 2), new Vector2(0.5f, 0.5f), 2f, 0, SpriteMeshType.FullRect);
            var go = new GameObject("Ground");
            var sr = go.AddComponent<SpriteRenderer>();
            sr.sprite = sprite;
            sr.drawMode = SpriteDrawMode.Tiled;
            sr.size = new Vector2(400, 400);
            sr.sortingOrder = -100;
        }

        // ---- per frame ----

        void Update()
        {
            if (_playerSprites == null || _monsterSprites == null || _effectSprites == null || _burstSprites == null) return;
            float dt = Time.deltaTime;
            _clock += dt;

            if (_hp.IsDead)
            {
                UpdateFx(dt);
                return; // game over: everything stops
            }

            UpdatePlayer(dt);
            UpdateBurst(dt);

            for (int i = _spawn.Tick(dt); i > 0; i--) SpawnMonster();
            for (int i = _fire.Tick(dt); i > 0; i--) FireBullet();

            UpdateMonsters(dt);
            UpdateBullets(dt);
            UpdateFx(dt);
        }

        void LateUpdate()
        {
            if (_player == null) return;
            var p = _player.transform.position;
            _cam.transform.position = new Vector3(p.x, p.y + BodyHeight, -10);
        }

        static Vec2 ReadMove()
        {
            var kb = Keyboard.current;
            var move = new Vec2(0, 0);
            if (kb != null)
            {
                if (kb.aKey.isPressed || kb.leftArrowKey.isPressed) move.X -= 1;
                if (kb.dKey.isPressed || kb.rightArrowKey.isPressed) move.X += 1;
                if (kb.sKey.isPressed || kb.downArrowKey.isPressed) move.Y -= 1;
                if (kb.wKey.isPressed || kb.upArrowKey.isPressed) move.Y += 1;
            }
            return move.Normalized();
        }

        void UpdatePlayer(float dt)
        {
            var move = ReadMove();
            bool moving = move.X != 0 || move.Y != 0;
            _facing = FacingMath.From(move, _facing);
            _player.transform.position += new Vector3(move.X, move.Y, 0) * (PlayerSpeed * dt);

            var anim = moving ? Anim.Walk : Anim.Idle;
            int col = SpriteGrid.Column(anim, SpriteGrid.FrameAt(_clock));
            _playerRenderer.sprite = _playerSprites[(int)_facing, col];
        }

        Vec2 PlayerPos => new Vec2(_player.transform.position.x, _player.transform.position.y);

        void SpawnMonster()
        {
            float halfH = CameraSize + 1f;
            float halfW = CameraSize * _cam.aspect + 1f;
            var c = _cam.transform.position;
            var p = SpawnMath.EdgePoint(new Vec2(c.x, c.y), halfW, halfH, Random.value);

            var go = new GameObject("Monster");
            go.transform.position = new Vector3(p.X, p.Y, 0);
            var sr = go.AddComponent<SpriteRenderer>();
            sr.sortingOrder = 10;
            _monsters.Add(new Monster { Go = go, Renderer = sr, Row = Random.Range(0, SpriteGrid.Rows) });
        }

        void UpdateMonsters(float dt)
        {
            var target = PlayerPos;
            int frame = SpriteGrid.FrameAt(_clock);
            foreach (var m in _monsters)
            {
                var pos = m.Go.transform.position;
                var here = new Vec2(pos.x, pos.y);
                var dir = (target - here).Normalized();
                if (dir.X != 0) m.Renderer.flipX = dir.X < 0; // sheet faces right

                bool inRange = Targeting.Hit(here, target, AttackRange);
                if (inRange)
                {
                    if (!m.Attacking)
                    {
                        m.Attacking = true;
                        m.AttackClock = 0;
                    }
                    m.AttackClock += dt;
                    for (int i = m.Attack.Tick(dt); i > 0; i--) _hp.Damage(AttackDamage);
                    m.Renderer.sprite = _monsterSprites[m.Row, SpriteGrid.Column(Anim.Action, SpriteGrid.FrameAt(m.AttackClock))];
                }
                else
                {
                    m.Attacking = false;
                    m.Go.transform.position = pos + new Vector3(dir.X, dir.Y, 0) * (MonsterSpeed * dt);
                    m.Renderer.sprite = _monsterSprites[m.Row, SpriteGrid.Column(Anim.Walk, frame)];
                }
            }
        }

        void OnGUI()
        {
            var style = new GUIStyle(GUI.skin.label) { fontSize = 28, fontStyle = FontStyle.Bold };
            style.normal.textColor = Color.white;
            GUI.Label(new Rect(16, 12, 300, 40), "HP: " + _hp.Current, style);
            if (_hp.IsDead)
            {
                style.alignment = TextAnchor.MiddleCenter;
                style.fontSize = 56;
                style.normal.textColor = Color.red;
                GUI.Label(new Rect(0, 0, Screen.width, Screen.height), "GAME OVER", style);
            }
        }

        Vec2 MonsterCenter(Monster m)
        {
            var p = m.Go.transform.position;
            return new Vec2(p.x, p.y + BodyHeight);
        }

        void FireBullet()
        {
            if (_monsters.Count == 0) return;
            var centers = new List<Vec2>(_monsters.Count);
            foreach (var m in _monsters) centers.Add(MonsterCenter(m));

            var origin = PlayerPos + new Vec2(0, BodyHeight);
            int i = Targeting.NearestIndex(origin, centers);
            if (i < 0) return;

            var dir = (centers[i] - origin).Normalized();
            float angle = EffectGrid.AngleDegrees(dir);

            var go = new GameObject("Bullet");
            go.transform.position = new Vector3(origin.X, origin.Y, 0);
            go.transform.rotation = Quaternion.Euler(0, 0, angle); // sheet points right
            go.transform.localScale = new Vector3(EffectScale, EffectScale, 1f);
            var sr = go.AddComponent<SpriteRenderer>();
            sr.sprite = EffectSprite(Effect.Bullet, 0);
            sr.sortingOrder = 30;
            _bullets.Add(new Bullet { Go = go, Renderer = sr, Dir = dir });

            SpawnFx(Effect.Muzzle, origin + dir * MuzzleDistance, angle);
        }

        void UpdateBullets(float dt)
        {
            for (int b = _bullets.Count - 1; b >= 0; b--)
            {
                var bullet = _bullets[b];
                var pos = bullet.Go.transform.position + new Vector3(bullet.Dir.X, bullet.Dir.Y, 0) * (BulletSpeed * dt);
                bullet.Go.transform.position = pos;
                bullet.Life -= dt;
                bullet.Age += dt;
                bullet.Renderer.sprite = EffectSprite(Effect.Bullet, EffectGrid.LoopFrame(Effect.Bullet, bullet.Age));

                bool used = bullet.Life <= 0;
                var bp = new Vec2(pos.x, pos.y);
                for (int m = _monsters.Count - 1; m >= 0 && !used; m--)
                {
                    if (Targeting.Hit(bp, MonsterCenter(_monsters[m]), BulletHitRadius))
                    {
                        var hitAt = MonsterCenter(_monsters[m]);
                        SpawnFx(Effect.Impact, bp, EffectGrid.AngleDegrees(bullet.Dir));
                        SpawnFx(Effect.Explosion, hitAt, 0f);
                        Destroy(_monsters[m].Go);
                        _monsters.RemoveAt(m);
                        used = true;
                    }
                }
                if (used)
                {
                    Destroy(bullet.Go);
                    _bullets.RemoveAt(b);
                }
            }
        }
    }
}
