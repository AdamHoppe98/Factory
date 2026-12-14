using System;

namespace Survivor.Core
{
    public struct Vec2
    {
        public float X;
        public float Y;

        public Vec2(float x, float y)
        {
            X = x;
            Y = y;
        }

        public float Length => (float)Math.Sqrt(X * X + Y * Y);
        public float SqrDistance(Vec2 o) => (X - o.X) * (X - o.X) + (Y - o.Y) * (Y - o.Y);

        public Vec2 Normalized()
        {
            float l = Length;
            return l < 1e-6f ? new Vec2(0, 0) : new Vec2(X / l, Y / l);
        }

        public static Vec2 operator +(Vec2 a, Vec2 b) => new Vec2(a.X + b.X, a.Y + b.Y);
        public static Vec2 operator -(Vec2 a, Vec2 b) => new Vec2(a.X - b.X, a.Y - b.Y);
        public static Vec2 operator *(Vec2 a, float s) => new Vec2(a.X * s, a.Y * s);
    }
}
