namespace Survivor.Core
{
    public enum Anim { Idle = 0, Walk = 1, Action = 2 }

    // Frame math for the even-grid sprite sheets (12 columns x 4 rows, 4 frames per animation).
    public static class SpriteGrid
    {
        public const int Columns = 12;
        public const int Rows = 4;
        public const int FramesPerAnim = 4;
        public const float FrameSeconds = 0.125f;

        public static int Column(Anim anim, int frame)
        {
            int f = ((frame % FramesPerAnim) + FramesPerAnim) % FramesPerAnim;
            return (int)anim * FramesPerAnim + f;
        }

        // Frame number for a running clock.
        public static int FrameAt(float time) => (int)(time / FrameSeconds) % FramesPerAnim;

        // Pixel x of a cell's left edge.
        public static int PixelX(int column, int cellWidth) => column * cellWidth;

        // Pixel y (Unity: from the bottom) of a cell's bottom edge, for a row counted from the top.
        public static int PixelY(int rowFromTop, int cellHeight) => (Rows - 1 - rowFromTop) * cellHeight;
    }
}
