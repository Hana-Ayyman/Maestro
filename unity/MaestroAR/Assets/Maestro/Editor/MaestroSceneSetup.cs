// Builds the Maestro AR scene, so nobody has to click it together (unity/README.md).
// Menu: Maestro > Create AR scene. Headless:
//   Unity.exe -batchmode -quit -projectPath unity/MaestroAR -executeMethod MaestroSceneSetup.CreateScene
//
// It makes what Vuforia's own "AR Camera" menu item makes (a camera with VuforiaBehaviour),
// adds the MaestroAR object, and sets the Vuforia options the scene needs. The license key
// is NOT set here: paste your own in Vuforia Configuration (it is personal and git-ignored).
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Vuforia;

public static class MaestroSceneSetup
{
    public const string ScenePath = "Assets/Maestro/MaestroAR.unity";
    public const string VirtualCamera = "OBS Virtual Camera";

    /// Opens the scene and presses Play. Menu: Maestro > Play AR scene. From a command line
    /// (no clicking in Unity at all):
    ///   Unity.exe -projectPath unity/MaestroAR -executeMethod MaestroSceneSetup.Play
    [MenuItem("Maestro/Play AR scene")]
    public static void Play()
    {
        if (EditorApplication.isPlaying) return;
        EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
        EditorApplication.EnterPlaymode();
    }

    [MenuItem("Maestro/Create AR scene")]
    public static void CreateScene()
    {
        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

        var light = new GameObject("Directional Light").AddComponent<Light>();
        light.type = LightType.Directional;
        light.transform.rotation = Quaternion.Euler(50, -30, 0);

        var arCamera = new GameObject("ARCamera") { tag = "MainCamera" };
        var camera = arCamera.AddComponent<Camera>();
        camera.clearFlags = CameraClearFlags.SolidColor;
        camera.backgroundColor = Color.black;
        camera.nearClipPlane = 0.05f;
        camera.farClipPlane = 2000f;
        arCamera.AddComponent<AudioListener>();
        arCamera.AddComponent<VuforiaBehaviour>();
        arCamera.AddComponent<DefaultInitializationErrorHandler>();

        new GameObject("MaestroAR").AddComponent<MaestroAR>();

        EditorSceneManager.SaveScene(scene, ScenePath);
        EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };

        // Both cards at once; read Maestro's virtual camera in Play Mode; keep running behind the web app.
        VuforiaConfiguration config = VuforiaConfiguration.Instance;
        if (!AssetDatabase.Contains(config))      // a new project has no configuration asset on disk yet
        {
            if (!AssetDatabase.IsValidFolder("Assets/Resources")) AssetDatabase.CreateFolder("Assets", "Resources");
            AssetDatabase.CreateAsset(config, "Assets/Resources/VuforiaConfiguration.asset");
        }
        config.Vuforia.MaxSimultaneousImageTargets = 2;
        config.PlayMode.PlayModeType = PlayModeType.WEBCAM;
        config.WebCam.DeviceNameSetInEditor = VirtualCamera;
        EditorUtility.SetDirty(config);
        PlayerSettings.runInBackground = true;
        AssetDatabase.SaveAssets();
        Debug.Log($"MaestroSceneSetup: wrote {ScenePath}; Play Mode camera = {VirtualCamera}");
    }
}
