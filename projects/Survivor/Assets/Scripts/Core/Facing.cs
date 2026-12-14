using System;

namespace Survivor.Core
{
    // Player sheet rows, top to bottom: down, left, right, up.
    public enum Facing { Down = 0, Left = 1, Right = 2, Up = 3 }

    public static class FacingMath
    {
        // Dominant axis wins; ties prefer horizontal. A zero vector keeps the current facing.
        public static Facing From(Vec2 dir, Facing current)
        {
            if (dir.X == 0 && dir.Y == 0) return current;
            if (Math.Abs(dir.X) >= Math.Abs(dir.Y)) return dir.X < 0 ? Facing.Left : Facing.Right;
            return dir.Y > 0 ? Facing.Up : Facing.Down;
        }
    }
}
