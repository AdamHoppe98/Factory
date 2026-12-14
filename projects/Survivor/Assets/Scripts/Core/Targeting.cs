using System.Collections.Generic;

namespace Survivor.Core
{
    public static class Targeting
    {
        // Index of the point nearest to "from", or -1 when the list is empty.
        public static int NearestIndex(Vec2 from, IList<Vec2> points)
        {
            int best = -1;
            float bestSqr = float.MaxValue;
            for (int i = 0; i < points.Count; i++)
            {
                float d = from.SqrDistance(points[i]);
                if (d < bestSqr)
                {
                    bestSqr = d;
                    best = i;
                }
            }
            return best;
        }

        public static bool Hit(Vec2 a, Vec2 b, float radius) => a.SqrDistance(b) <= radius * radius;
    }
}
