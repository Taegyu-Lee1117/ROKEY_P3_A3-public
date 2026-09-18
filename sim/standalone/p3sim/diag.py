"""Diagnostics for unexplained ends and belt physics. Isaac imports stay inside functions.

9/17 master02: window mode runs ended with kit_running=False after 12-788 wall s, no timeline STOP, screen not idle
or locked. These hooks record who asked Kit to quit and where Kit writes its own log.
"""

import traceback

# carb logging settings. /log/file is the Kit log path; /log/fileFlushLevel is our reading of carb's logging settings
# (flush every line at or above this level so the end of the file survives a hard exit). Not verified on 5.1.
KIT_LOG_SETTINGS = ("/log/file", "/log/fileFlushLevel", "/log/level", "/log/fileLogLevel")


def kit_log_args(path, verbose=False):
    """Extra Kit command-line arguments that fix the Kit log file path (empty path: keep Kit's default). verbose also
    writes Verbose lines to that file (large: 9/17 an Info-level file had no line before an unexplained STOP)."""
    if not path:
        return []
    args = [f"--/log/file={path}", "--/log/fileAppend=false", "--/log/fileFlushLevel=verbose"]
    if verbose:
        args.append("--/log/fileLogLevel=verbose")
    return args


def timeline_state():
    """Kit timeline times and looping at this moment, for a STOP nobody asked for. Missing methods are named."""
    import omni.timeline

    timeline = omni.timeline.get_timeline_interface()
    out = {}
    for name in ("get_current_time", "get_start_time", "get_end_time", "is_looping", "is_playing", "is_stopped",
                 "get_time_codes_per_seconds"):
        method = getattr(timeline, name, None)
        try:
            out[name] = method() if method is not None else "missing"
        except Exception as exc:  # diagnostics must not end the stage
            out[name] = f"<{type(exc).__name__}>"
    return out


def python_stack(frames=12):
    return " | ".join(line.strip().replace("\n", " ") for line in traceback.format_stack()[-frames - 1:-1])


def public_fields(obj, limit=12):
    """name=value for an object's public non-callable attributes (for binding responses whose fields we have not
    confirmed on 5.1)."""
    out = []
    for name in dir(obj):
        if name.startswith("_"):
            continue
        try:
            value = getattr(obj, name)
        except Exception as exc:  # a binding property can raise; record it instead
            value = f"<{type(exc).__name__}>"
        if callable(value):
            continue
        out.append(f"{name}={value}")
        if len(out) >= limit:
            break
    return out


def kit_log_settings():
    import carb.settings

    settings = carb.settings.get_settings()
    return {key: settings.get(key) for key in KIT_LOG_SETTINGS}


def subscribe_quit(log):
    """Log POST_QUIT (someone requested Kit to quit) with the Python stack at that moment. Returns the subscription
    (keep it alive) or None. Isaac Sim 5.1.0 uses the same stream in isaacsim.code_editor.jupyter:
    omni.kit.app.get_app().get_shutdown_event_stream() and omni.kit.app.POST_QUIT_EVENT_TYPE."""
    import omni.kit.app

    try:
        stream = omni.kit.app.get_app().get_shutdown_event_stream()
        post_quit = omni.kit.app.POST_QUIT_EVENT_TYPE
    except Exception as exc:  # diagnostics must not end the stage
        log(f"quit_watch unavailable reason={type(exc).__name__}: {exc}")
        return None

    def on_event(event):
        kind = "POST_QUIT" if event.type == post_quit else f"type={event.type}"
        try:
            payload = dict(event.payload)
        except Exception:  # payload may not be a mapping
            payload = str(getattr(event, "payload", None))
        stack = " | ".join(line.strip().replace("\n", " ") for line in traceback.format_stack()[-8:-1])
        log(f"kit_shutdown_event {kind} payload={payload} python_stack={stack}")

    try:
        subscription = stream.create_subscription_to_pop(on_event, name="p3sim.quit_watch", order=0)
    except Exception as exc:  # diagnostics must not end the stage
        log(f"quit_watch unavailable reason={type(exc).__name__}: {exc}")
        return None
    log("quit_watch on=shutdown_event_stream(POST_QUIT) window_close=못 찾음(5.1 API 미확인)")
    return subscription


def query_rigid_body(stage, path, log, label):
    """PhysX property query of a rigid body and its colliders (what PhysX parsed, not the USD attributes).
    Query API as in Isaac Sim's URDF exporter: omni.physx.get_physx_property_query_interface().query_prim with
    PhysxPropertyQueryMode.QUERY_RIGID_BODY_WITH_COLLIDERS. Response fields are dumped generically."""
    try:
        from omni.physx import get_physx_property_query_interface
        from omni.physx.bindings._physx import PhysxPropertyQueryMode
        from pxr import PhysicsSchemaTools, UsdUtils
    except ImportError as exc:
        log(f"physx_query {label} unavailable reason={exc}")
        return
    lines = []
    try:
        cache = UsdUtils.StageCache.Get()
        stage_id = cache.GetId(stage).ToLongInt()
        if not stage_id:
            cache.Insert(stage)
            stage_id = cache.GetId(stage).ToLongInt()
        get_physx_property_query_interface().query_prim(
            stage_id=stage_id,
            prim_id=PhysicsSchemaTools.sdfPathToInt(path),
            query_mode=PhysxPropertyQueryMode.QUERY_RIGID_BODY_WITH_COLLIDERS,
            rigid_body_fn=lambda info: lines.append("rigid_body " + " ".join(public_fields(info))),
            collider_fn=lambda info: lines.append("collider " + " ".join(public_fields(info))),
        )
    except Exception as exc:  # diagnostics must not end the stage
        log(f"physx_query {label} path={path} failed {type(exc).__name__}: {exc}")
        return
    if not lines:
        log(f"physx_query {label} path={path} no response")
    for line in lines:
        log(f"physx_query {label} path={path} {line}")
