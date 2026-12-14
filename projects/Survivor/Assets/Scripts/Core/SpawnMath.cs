namespace Survivor.Core
{
    public static class SpawnMath
    {
        // Point on a rectangle (centered at "center", half-size halfW x halfH) for t in [0,1) along its perimeter.
        public static Vec2 EdgePoint(Vec2 center, float halfW, float halfH, float t)
        {
            t = t - (float)System.Math.Floor(t);
            float w = 2 * halfW, h = 2 * halfH;
            float d = t * 2 * (w + h);
            if (d < w) return new Vec2(center.X - halfW + d, center.Y + halfH);
            d -= w;
            if (d < h) return new Vec2(center.X + halfW, center.Y + halfH - d);
            d -= h;
            if (d < w) return new Vec2(center.X + halfW - d, center.Y - halfH);
            d -= w;
            return new Vec2(center.X - halfW, center.Y - halfH + d);
        }
    }
}
