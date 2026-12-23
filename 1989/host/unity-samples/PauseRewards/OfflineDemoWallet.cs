using UnityEngine;
using UnityEngine.UI;

namespace Roto.Samples {
    // A disposable balance for an owned project's test scene. No persistence, commerce,
    // network or connection to another game's wallet. Wire this as a dynamic int event.
    public sealed class OfflineDemoWallet : MonoBehaviour {
        [SerializeField] Text readout;
        public int Balance { get; private set; }
        void Start() { Paint(); }
        public void CreditTestCoins(int amount) {
            if (!(Application.isEditor || Debug.isDebugBuild) || amount != 1000 || Balance > int.MaxValue - amount) return;
            Balance += amount;
            Paint();
        }
        void Paint() { if (readout != null) readout.text = "Test coins: " + Balance; }
    }
}
