// Loads Vuforia's Play Mode camera driver (UnityDriver.dll) before Vuforia starts.
//
// Vuforia opens that library by its bare name, which only works if Unity has already loaded
// it. After a fresh start of the editor Unity had not ("Preloading 0 native plugins"), and
// pressing Play failed with "Failed to initialize Vuforia Engine" / DRIVER_CONFIG_LOAD_ERROR
// ("Failed to open dynamic library UnityDriver.dll" in the Editor log). It only worked in a
// session where something had made Unity refresh its plugins, such as editing the Vuforia
// configuration. Loading it here by its full path makes Play work every time.
//
// Windows editor only: that is where the scene runs (unity/README.md).
#if UNITY_EDITOR_WIN
using System;
using System.IO;
using System.Runtime.InteropServices;
using UnityEngine;

static class VuforiaDriverPreload
{
    [DllImport("kernel32", SetLastError = true, CharSet = CharSet.Unicode)]
    static extern IntPtr LoadLibraryW(string path);

    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Load()
    {
        var package = UnityEditor.PackageManager.PackageInfo.FindForAssetPath("Packages/com.ptc.vuforia.engine/package.json");
        if (package == null)
        {
            Debug.LogWarning("VuforiaDriverPreload: the Vuforia package is not in the project (python unity/add_vuforia.py).");
            return;
        }
        string dll = Path.Combine(package.resolvedPath, "Vuforia", "Plugins", "Windows", "x64", "UnityDriver.dll");
        if (!File.Exists(dll))
            Debug.LogWarning($"VuforiaDriverPreload: {dll} not found.");
        else if (LoadLibraryW(dll) == IntPtr.Zero)
            Debug.LogWarning($"VuforiaDriverPreload: could not load {dll} (Windows error {Marshal.GetLastWin32Error()}).");
        else
            Debug.Log("VuforiaDriverPreload: Vuforia camera driver loaded.");
    }
}
#endif
