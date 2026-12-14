using Survivor.Core;
using UnityEngine;

namespace Survivor.Game
{
    // Entry point: sits on the Bootstrap object in SampleScene.
    // The game builds all its objects in code from here, so no scene or prefab edits are needed.
    public class Bootstrap : MonoBehaviour
    {
        void Awake()
        {
            Debug.Log(GameInfo.StartMessage());
            gameObject.AddComponent<GameController>();
        }
    }
}
