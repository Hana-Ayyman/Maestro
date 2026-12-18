// Maestro AR scene (Phase IV rubric item "Display AR object"), with Vuforia Engine.
//
// Two printed cards are the two surfaces (StreamingAssets/Cards, made by unity/make_cards.py):
//   card-record.png   -> a vinyl record lying on the card; its label shows the current song
//   card-speaker.png  -> a speaker standing on the card
// Each object is a child of its card's Image Target, so it moves, tilts and scales with the
// card (also when the card rests on a hand). Both cards can be in view at once.
// The record spins and the speaker pulses only while Maestro is playing: the play state is
// polled from the gesture module (GET http://127.0.0.1:8766/state).
//
// The objects are shown in the Maestro web app, not only here: about 15 times a second this
// renders just the two objects on a transparent background, at the camera frame's size, and
// posts that picture to the gesture module (POST /overlay), which draws it into the app's
// camera card. So this window only has to be open and playing, behind the app.
//
// The camera picture comes from Maestro, not from the webcam itself: the gesture module owns
// the webcam and republishes it as a virtual camera, which is chosen in
// Vuforia Configuration > Play Mode > Camera Device. Setup: unity/README.md.
//
// Attach this to an empty GameObject in a scene that has a Vuforia AR Camera.
// It assumes the usual Image Target frame: the card lies in the local X-Z plane, local +Y
// points up out of the card, and one unit is one metre.
using System.Collections;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.Networking;
using Vuforia;

public class MaestroAR : MonoBehaviour
{
    public string stateUrl = "http://127.0.0.1:8766/state";
    [Tooltip("Where the rendered objects are sent, to appear in the Maestro app's camera card.")]
    public string overlayUrl = "http://127.0.0.1:8766/overlay";
    [Tooltip("Overlay pictures sent per second.")]
    public float overlayFps = 15f;
    [Tooltip("Printed width of each card, in metres.")]
    public float cardWidthMetres = 0.12f;
    [Tooltip("Size of the song text on the record's label. Tune in the editor if it does not fit.")]
    public float labelTextScale = 0.0009f;

    const float RecordDegPerSecond = 33.333f * 360f / 60f;      // 33 1/3 rpm
    const float PollSeconds = 0.5f;
    const int OverlayLayer = 8;                                  // only the two objects are on it
    static readonly Color Vinyl = new Color(0.09f, 0.09f, 0.10f);
    static readonly Color Groove = new Color(0.23f, 0.22f, 0.25f);
    static readonly Color LabelPurple = new Color32(0x7C, 0x5C, 0xFF, 0xFF);   // the Maestro gesture colour
    static readonly Color SpeakerBox = new Color(0.13f, 0.13f, 0.16f);
    static readonly Color SpeakerCone = new Color(0.55f, 0.55f, 0.60f);

    [System.Serializable]
    class PlayState { public bool playing; public string title; public string artist; public int width; public int height; }

    bool playing;
    string shownLabel;
    bool stateReachable = true;
    Transform recordSpinner;
    TextMesh labelText;
    Transform speakerCone;
    Vector3 coneScale;

    // the overlay sent to Maestro
    readonly List<ImageTargetBehaviour> targets = new List<ImageTargetBehaviour>();
    Camera arCamera, overlayCamera;
    RenderTexture overlayTexture;
    Texture2D overlayPixels;
    int frameWidth = 640, frameHeight = 480;                     // Maestro's camera frame; updated from /state
    float nextOverlayTime;
    bool sendingOverlay;

    void Awake()
    {
        // Both cards at once. Must be set before Vuforia starts (also set it in Vuforia Configuration).
        VuforiaConfiguration.Instance.Vuforia.MaxSimultaneousImageTargets = 2;
    }

    void Start()
    {
        // Vuforia may already be running when this object starts: then the event has passed.
        if (VuforiaApplication.Instance.IsRunning) CreateTargets();
        else VuforiaApplication.Instance.OnVuforiaStarted += CreateTargets;
        StartCoroutine(PollState());
    }

    void OnDestroy()
    {
        VuforiaApplication.Instance.OnVuforiaStarted -= CreateTargets;
    }

    void CreateTargets()
    {
        Transform record = CreateTarget("card-record.png", "MaestroRecord");
        if (record != null) BuildRecord(record);
        Transform speaker = CreateTarget("card-speaker.png", "MaestroSpeaker");
        if (speaker != null) BuildSpeaker(speaker);
        SetLabel("Maestro", "");
        foreach (ImageTargetBehaviour target in targets)
            foreach (Transform t in target.GetComponentsInChildren<Transform>(true))
                if (t != target.transform) t.gameObject.layer = OverlayLayer;
        CreateOverlayCamera();
    }

    /// An Image Target made at runtime from a card picture (Vuforia "Instant Image Target").
    Transform CreateTarget(string file, string targetName)
    {
        string path = Path.Combine(Application.streamingAssetsPath, "Cards", file);
        if (!File.Exists(path))
        {
            Debug.LogError($"MaestroAR: {path} is missing. Run: python unity/make_cards.py");
            return null;
        }
        var texture = new Texture2D(2, 2);
        texture.LoadImage(File.ReadAllBytes(path));              // readable, 1200 x 1200 (limit 2048)
        ImageTargetBehaviour target = VuforiaBehaviour.Instance.ObserverFactory.CreateImageTarget(texture, cardWidthMetres, targetName);
        if (target == null)
        {
            Debug.LogError($"MaestroAR: Vuforia could not create the target {targetName} (is the license key set?).");
            return null;
        }
        // Shows the children while the card is tracked and hides them when it is lost.
        // "Tracked" only: by default the handler also keeps an object up while Vuforia merely
        // remembers where the card was (EXTENDED_TRACKED), so with a webcam, which never moves,
        // the object stayed in the air after its card was taken away.
        var handler = target.gameObject.AddComponent<DefaultObserverEventHandler>();
        handler.StatusFilter = DefaultObserverEventHandler.TrackingStatusFilter.Tracked;
        targets.Add(target);
        return target.transform;
    }

    // -- the two objects, built from primitives (no model files) -----------------------------

    void BuildRecord(Transform card)
    {
        float w = cardWidthMetres;
        recordSpinner = new GameObject("Record").transform;
        recordSpinner.SetParent(card, false);
        recordSpinner.localPosition = new Vector3(0, 0.004f, 0);          // just above the paper

        Disc(recordSpinner, "Vinyl", w * 0.96f, 0.0000f, Vinyl);
        // alternating rings, each a little higher, read as grooves from above
        float[] rings = { 0.88f, 0.84f, 0.74f, 0.70f, 0.60f, 0.56f, 0.46f, 0.42f };
        for (int i = 0; i < rings.Length; i++)
            Disc(recordSpinner, "Groove", w * 0.96f * rings[i], 0.0002f * (i + 1), i % 2 == 0 ? Groove : Vinyl);
        Disc(recordSpinner, "Label", w * 0.96f * 0.36f, 0.0020f, LabelPurple);
        Disc(recordSpinner, "Hole", w * 0.96f * 0.04f, 0.0022f, Vinyl);

        // a light strip from the label to the rim, so the spin is visible
        Transform shine = Primitive(PrimitiveType.Cube, recordSpinner, "Shine", SpeakerCone);
        shine.localScale = new Vector3(w * 0.26f, 0.0004f, w * 0.006f);
        shine.localPosition = new Vector3(w * 0.33f, 0.0019f, 0);

        // song title and artist, lying on the label; it turns with the record
        var text = new GameObject("LabelText");
        text.transform.SetParent(recordSpinner, false);
        text.transform.localPosition = new Vector3(0, 0.0030f, 0);          // above the label's top face (0.0025)
        text.transform.localRotation = Quaternion.Euler(90, 0, 0);          // flat, readable from above
        text.transform.localScale = Vector3.one * labelTextScale;
        labelText = text.AddComponent<TextMesh>();
        Font font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
        labelText.font = font;
        text.GetComponent<MeshRenderer>().sharedMaterial = font.material;
        labelText.fontSize = 48;
        labelText.anchor = TextAnchor.MiddleCenter;
        labelText.alignment = TextAlignment.Center;
        labelText.color = Color.white;
    }

    void BuildSpeaker(Transform card)
    {
        float w = cardWidthMetres;
        var root = new GameObject("Speaker").transform;
        root.SetParent(card, false);

        Vector3 box = new Vector3(w * 0.55f, w * 0.85f, w * 0.40f);
        Transform cabinet = Primitive(PrimitiveType.Cube, root, "Cabinet", SpeakerBox);
        cabinet.localScale = box;
        cabinet.localPosition = new Vector3(0, box.y / 2, 0);              // standing on the card

        // The front is the side towards the bottom edge of the card (-Z), where the viewer is.
        float front = -box.z / 2 - 0.0015f;
        speakerCone = FrontDisc(root, "Woofer", w * 0.40f, new Vector3(0, box.y * 0.36f, front), SpeakerCone);
        coneScale = speakerCone.localScale;
        FrontDisc(root, "WooferCap", w * 0.14f, new Vector3(0, box.y * 0.36f, front - 0.0015f), SpeakerBox);
        FrontDisc(root, "Tweeter", w * 0.16f, new Vector3(0, box.y * 0.78f, front), LabelPurple);
    }

    /// A flat disc lying on the card (Unity's cylinder is 1 wide and 2 high).
    Transform Disc(Transform parent, string name, float diameter, float y, Color colour)
    {
        Transform t = Primitive(PrimitiveType.Cylinder, parent, name, colour);
        t.localScale = new Vector3(diameter, 0.0005f, diameter);
        t.localPosition = new Vector3(0, y, 0);
        return t;
    }

    /// A flat disc standing upright, facing the front (-Z).
    Transform FrontDisc(Transform parent, string name, float diameter, Vector3 position, Color colour)
    {
        Transform t = Primitive(PrimitiveType.Cylinder, parent, name, colour);
        t.localRotation = Quaternion.Euler(90, 0, 0);
        t.localScale = new Vector3(diameter, 0.001f, diameter);
        t.localPosition = position;
        return t;
    }

    Transform Primitive(PrimitiveType type, Transform parent, string name, Color colour)
    {
        GameObject go = GameObject.CreatePrimitive(type);
        go.name = name;
        Destroy(go.GetComponent<Collider>());
        go.transform.SetParent(parent, false);
        go.GetComponent<Renderer>().material.color = colour;
        return go.transform;
    }

    // -- the objects, sent to the Maestro app -------------------------------------------------

    /// A second camera at the AR camera's place that sees only the two objects, with a
    /// transparent background. It renders on demand into a texture the size of Maestro's frame.
    void CreateOverlayCamera()
    {
        arCamera = VuforiaBehaviour.Instance.GetComponent<Camera>();
        var go = new GameObject("MaestroOverlayCamera");
        go.transform.SetParent(arCamera.transform, false);
        overlayCamera = go.AddComponent<Camera>();
        overlayCamera.enabled = false;                           // rendered by hand, in LateUpdate
        overlayCamera.clearFlags = CameraClearFlags.SolidColor;
        overlayCamera.backgroundColor = new Color(0, 0, 0, 0);
        overlayCamera.cullingMask = 1 << OverlayLayer;
        overlayCamera.nearClipPlane = arCamera.nearClipPlane;
        overlayCamera.farClipPlane = arCamera.farClipPlane;
        overlayCamera.allowHDR = false;
    }

    bool AnyCardTracked()
    {
        foreach (ImageTargetBehaviour target in targets)
            if (target != null && target.TargetStatus.Status == Status.TRACKED) return true;
        return false;
    }

    /// Vuforia sets the AR camera's projection for this window, where the camera picture is
    /// scaled to fill the window and cropped. Maestro needs the objects over the whole,
    /// uncropped camera frame: the same lens, at the frame's own shape.
    static Matrix4x4 FullFrameProjection(Matrix4x4 p, float frameAspect)
    {
        float m00 = Mathf.Min(p.m00, p.m11 / frameAspect);
        float m11 = m00 * frameAspect;
        Matrix4x4 m = p;
        m.m02 = p.m02 * m00 / p.m00;
        m.m12 = p.m12 * m11 / p.m11;
        m.m00 = m00;
        m.m11 = m11;
        return m;
    }

    void LateUpdate()
    {
        if (overlayCamera == null || sendingOverlay || Time.unscaledTime < nextOverlayTime) return;
        if (!AnyCardTracked()) return;                           // nothing sent: Maestro drops the objects after 0.4 s
        nextOverlayTime = Time.unscaledTime + 1f / Mathf.Max(overlayFps, 1f);

        if (overlayTexture == null || overlayTexture.width != frameWidth || overlayTexture.height != frameHeight)
        {
            if (overlayTexture != null) overlayTexture.Release();
            overlayTexture = new RenderTexture(frameWidth, frameHeight, 24, RenderTextureFormat.ARGB32) { antiAliasing = 4 };
            overlayPixels = new Texture2D(frameWidth, frameHeight, TextureFormat.RGBA32, false);
        }
        overlayCamera.projectionMatrix = FullFrameProjection(arCamera.projectionMatrix, (float)frameWidth / frameHeight);
        overlayCamera.targetTexture = overlayTexture;
        overlayCamera.Render();

        RenderTexture previous = RenderTexture.active;
        RenderTexture.active = overlayTexture;
        overlayPixels.ReadPixels(new Rect(0, 0, frameWidth, frameHeight), 0, 0);
        RenderTexture.active = previous;
        StartCoroutine(SendOverlay(overlayPixels.EncodeToPNG()));
    }

    IEnumerator SendOverlay(byte[] png)
    {
        sendingOverlay = true;                                   // one at a time: never queue pictures
        using (var request = new UnityWebRequest(overlayUrl, UnityWebRequest.kHttpVerbPOST))
        {
            request.uploadHandler = new UploadHandlerRaw(png) { contentType = "image/png" };
            request.timeout = 1;
            yield return request.SendWebRequest();               // a failure is ignored: the state poll reports Maestro being away
        }
        sendingOverlay = false;
    }

    // -- play state from Maestro -------------------------------------------------------------

    IEnumerator PollState()
    {
        var wait = new WaitForSeconds(PollSeconds);
        while (true)
        {
            using (UnityWebRequest request = UnityWebRequest.Get(stateUrl))
            {
                request.timeout = 1;
                yield return request.SendWebRequest();
                bool ok = request.result == UnityWebRequest.Result.Success;
                PlayState state = null;
                if (ok)
                {
                    try { state = JsonUtility.FromJson<PlayState>(request.downloadHandler.text); }
                    catch (System.Exception) { ok = false; }
                }
                ok = ok && state != null;
                if (ok != stateReachable)                        // said once, not on every poll
                {
                    stateReachable = ok;
                    if (ok) Debug.Log("MaestroAR: connected to Maestro.");
                    else Debug.LogWarning($"MaestroAR: no answer from {stateUrl}. Is Maestro running (start-maestro.bat)? Objects stay still until it is.");
                }
                playing = ok && state.playing;
                if (ok && state.width > 0 && state.height > 0) { frameWidth = state.width; frameHeight = state.height; }
                if (ok && !string.IsNullOrEmpty(state.title)) SetLabel(state.title, state.artist);
                else SetLabel("Maestro", "");
            }
            yield return wait;
        }
    }

    void SetLabel(string title, string artist)
    {
        string text = string.IsNullOrEmpty(artist) ? Shorten(title, 16) : Shorten(title, 16) + "\n" + Shorten(artist, 18);
        if (labelText == null || text == shownLabel) return;
        shownLabel = text;
        labelText.text = text;
    }

    static string Shorten(string s, int max)
    {
        s = s ?? "";
        return s.Length <= max ? s : s.Substring(0, max - 2) + "..";
    }

    void Update()
    {
        if (!playing) return;
        if (recordSpinner != null)
            recordSpinner.Rotate(0, RecordDegPerSecond * Time.deltaTime, 0, Space.Self);
        if (speakerCone != null)
        {
            float pulse = 1f + 0.08f * Mathf.Sin(Time.time * 2f * Mathf.PI * 2f);    // about 2 beats a second
            speakerCone.localScale = new Vector3(coneScale.x * pulse, coneScale.y, coneScale.z * pulse);
        }
    }
}
