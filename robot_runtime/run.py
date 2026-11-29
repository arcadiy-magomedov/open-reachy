"""50Hz wall-paced MuJoCo runner; telemetry is simulation timing, not hardware validation."""

import argparse
import csv
import json
from pathlib import Path
import time
from contextlib import nullcontext

import mujoco.viewer
import numpy as np

from robot_runtime.mujoco_backend import MuJoCoBackend
from robot_runtime.planner import OrganicGenerator, RetargetableGenerator


def run_paced(backend, generator, seconds: float, rate_hz: float = 50.,
              clock=time.perf_counter, sleep=time.sleep, on_tick=None,
              after_tick=None, should_continue=None) -> tuple[dict, list]:
    if not np.isfinite(seconds) or seconds < .02 or rate_hz != 50:
        raise ValueError("Use positive bounded duration and the supported 50Hz runner")
    period = 1/rate_hz
    rows, errors = [], []
    start, previous_start = clock(), None
    observation = backend.observe()
    for index in range(round(seconds*rate_hz)):
        if should_continue is not None and not should_continue():
            break
        scheduled_start = start+index*period
        sleep(max(0., scheduled_start-clock()))
        actual_start = clock()
        try:
            if on_tick is not None:
                event_count = len(getattr(generator, "events", []))
                on_tick(index*period, observation)
                for event in getattr(generator, "events", [])[event_count:]:
                    event["wall_request_elapsed_s"] = actual_start-start
                    event["observed_simulation_time_s"] = observation.simulation_time_s
            command = generator.generate(index*period, observation)
            if abs(command.timestamp_s-index*period) > 1e-9:
                raise ValueError("Generator returned a mismatched control timestamp")
            observation = backend.advance(command, period)
            if after_tick is not None:
                after_tick()
        except Exception as exc:
            errors.append(f"{type(exc).__name__}: {exc}")
            backend.hold()
            break
        end = clock()
        rows.append({
            "index": index, "command_timestamp_s": index*period,
            "simulation_time_s": observation.simulation_time_s,
            "wall_elapsed_s": end-start, "work_ms": (end-actual_start)*1000,
            "wake_lateness_ms": max(0., actual_start-scheduled_start)*1000,
            "cycle_interval_ms": 0. if previous_start is None else (actual_start-previous_start)*1000,
            "deadline_missed": end > scheduled_start+period,
            "sequence": command.label,
            "eye_expression": command.leds.expression,
            "eye_gaze_x": command.leds.gaze[0], "eye_gaze_y": command.leds.gaze[1],
            "eye_brightness": command.leds.brightness, "eye_blink": command.leds.blink,
        })
        previous_start = actual_start
    sleep(max(0., start+len(rows)*period-clock()))
    backend.hold()
    work = np.array([row["work_ms"] for row in rows])
    intervals = np.array([row["cycle_interval_ms"] for row in rows[1:]])
    summary = {
        "passed": not errors and len(rows) == round(seconds*rate_hz),
        "requested_duration_s": seconds,
        "errors": errors, "cycles": len(rows), "target_rate_hz": rate_hz,
        "physics_timestep_s": float(backend.model.opt.timestep),
        "physics_substeps_per_cycle": round(period/backend.model.opt.timestep),
        "wall_elapsed_s": clock()-start, "simulation_elapsed_s": observation.simulation_time_s,
        "deadline_misses": sum(row["deadline_missed"] for row in rows),
        "work_ms": {name: float(value) for name, value in zip(
            ("min", "mean", "p95", "p99", "max"),
            [work.min(), work.mean(), *np.percentile(work, [95, 99]), work.max()])} if len(work) else {},
        "cycle_interval_mean_ms": float(intervals.mean()) if len(intervals) else None,
        "cycle_jitter_std_ms": float(intervals.std()) if len(intervals) else None,
        "cycle_jitter_max_abs_ms": float(np.max(np.abs(intervals-period*1000))) if len(intervals) else None,
        "maximum_wake_lateness_ms": max([row["wake_lateness_ms"] for row in rows] or [0.]),
        "metrics": backend.metrics, "retarget_events": getattr(generator, "events", []),
        "physical_hardware_used": False, "physical_real_time_guarantee": False,
        "hold_on_end_or_error": True,
        "timing_scope": "Planning, command validation, IK, ten actual MuJoCo 2ms "
                        "substeps and optional native viewer per wall-paced20ms cycle. "
                        "Simulator time and measured host scheduling are distinct.",
    }
    return summary, rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    root = Path(__file__).resolve().parents[1]
    parser.add_argument("--model", type=Path, default=root / "outputs/simulation/model")
    parser.add_argument("--output", type=Path, default=root / "outputs/runtime")
    parser.add_argument("--seconds", type=float, default=36.)
    parser.add_argument("--retarget-at", type=float, default=14.)
    parser.add_argument("--blend-seconds", type=float, default=4.)
    parser.add_argument("--view", action="store_true")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    backend = MuJoCoBackend.load(args.model)
    generator = RetargetableGenerator(OrganicGenerator("A", backend.params["head_z_offset"]))
    retargeted = False

    def retarget(timestamp_s, observation):
        nonlocal retargeted
        if not retargeted and timestamp_s >= args.retarget_at:
            generator.retarget(timestamp_s, OrganicGenerator("B", backend.params["head_z_offset"]),
                               args.blend_seconds)
            retargeted = True

    context = mujoco.viewer.launch_passive(backend.model, backend.data) if args.view else nullcontext()
    with context as viewer:
        if viewer is not None:
            backend.lock = viewer.lock
            viewer.cam.lookat[:] = [0, 0, .16]
            viewer.cam.distance, viewer.cam.azimuth, viewer.cam.elevation = .60, 145, -12
            viewer.opt.geomgroup[3:] = 0
        report, rows = run_paced(
            backend, generator, args.seconds, on_tick=retarget,
            after_tick=viewer.sync if viewer is not None else None,
            should_continue=viewer.is_running if viewer is not None else None)
    (args.output / "diagnostics.json").write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")
    if rows:
        with (args.output / "cycles.csv").open("w", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(rows)
    print(json.dumps(report, indent=2, allow_nan=False))
    raise SystemExit(0 if report["passed"] else 1)


if __name__ == "__main__":
    main()
