using System;

namespace Survivor.Core
{
    public enum Effect { Bullet = 0, Muzzle = 1, Impact = 2, Explosion = 3 }

    // Frame math for the effects sheet (8 columns x 4 rows, one effect per row, rows use different frame counts).
    public static class EffectGrid
    {
        public const int Columns = 8;
        public const int Rows = 4;
        public const float FrameSeconds = 0.06f;

        public static int FrameCount(Effect e)
        {
            switch (e)
            {
                case Effect.Bullet: return 6;
                case Effect.Muzzle: return 4;
                case Effect.Impact: return 6;
                default: return 8;
            }
        }

        // Looping frame (the bullet in flight).
        public static int LoopFrame(Effect e, float age)
        {
            int n = FrameCount(e);
            return (int)(Math.Max(0f, age) / FrameSeconds) % n;
        }

        // One-shot frame; clamps to the last frame.
        public static int OnceFrame(Effect e, float age)
        {
            int f = (int)(Math.Max(0f, age) / FrameSeconds);
            return Math.Min(f, FrameCount(e) - 1);
        }

        public static bool IsFinished(Effect e, float age) => age >= FrameCount(e) * FrameSeconds;

        // Angle in degrees of a direction, for a sprite that points right.
        public static float AngleDegrees(Vec2 dir) => (float)(Math.Atan2(dir.Y, dir.X) * 180.0 / Math.PI);
    }
}
