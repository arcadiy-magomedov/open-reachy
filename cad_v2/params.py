"""Master parametric specification for Reachy Mini Pi-4 CAD v2.

Single source of truth for exterior scale, shell wall thickness, tolerances,
mechanism elevation (zero stilts!), hardware envelopes, and fastener sizing.
Creates a live FreeCAD MasterParameters object read dynamically on recompute.
"""
import json
import math

DEFAULT_PARAMS = {
    # --- Master User-Editable Exterior & Print Parameters ---
    "ExteriorScale": 1.20,          # Uniform exterior scale (hardware stays real size k=1.0)
    "ShellWall": 2.4,               # Printable shell wall thickness (mm)
    "FootWall": 3.0,                # Stationary foot skirt wall thickness (mm)
    "FootFloor": 2.4,               # Stationary foot floor thickness (mm)
    "FitClearance": 0.25,           # General printable assembly slip clearance (mm)
    "SeamClearance": 0.20,          # Shell-to-shell seam gap (mm)
    "FastenerClearance": 0.25,      # Through-hole clearance over nominal screw OD (mm)
    "BodySeamZRef": 66.5,           # Reference (k=1) Z split between BodyLower and BodyUpper (mm)
    "HeadSeamXRef": 17.5,           # Reference (k=1) X split between HeadRear and HeadFront (mm)
    "YawLimitDeg": 60.0,            # Selected ±60 deg (120 deg total) mechanical & software stop
    # --- Reference Original Reachy Mini Key Anchor Coordinates (k=1.0, mm) ---
    "RefNeckTopZ": 186.0,           # Head underside seat Z in k=1 reference
    "RefHeadCenterZ": 229.5,        # Eye/head centerline Z in k=1 reference
    "RefLeftEyeY": -32.5,           # Original left eye Y center (k=1)
    "RefRightEyeY": 32.5,           # Original right eye Y center (k=1)
    "RefLeftEyeDia": 40.0,          # Original left eye aperture diameter (k=1)
    "RefRightEyeDia": 30.0,         # Original right eye aperture diameter (k=1)
    "RefCameraZ": 208.5,            # Original chin camera Z center (k=1)
    "RefBearingZ": 16.8,            # Real-size 85x110x13 bearing bottom Z (unscaled!)
    "BearingID": 85.0,              # Real SKF 61817 / 6817 bore (mm, unscaled)
    "BearingOD": 110.0,             # Real bearing OD (mm, unscaled)
    "BearingWidth": 13.0,           # Real bearing height (mm, unscaled)
    # --- Real-Size Hardware Envelopes (NEVER scaled with ExteriorScale) ---
    "XL330Width": 20.0,
    "XL330Depth": 24.0,
    "XL330Height": 34.0,
    "Pi4Length": 85.0,
    "Pi4Width": 56.0,
    "Pi4Thickness": 1.6,
    "Pi4HoleX": 58.0,
    "Pi4HoleY": 49.0,
    "FanSize": 25.0,
    "FanDepth": 10.0,
    "HeatsinkSize": 18.0,
    "HeatsinkHeight": 10.0,
    "SpeakerDia": 52.5,
    "SpeakerLugSpan": 68.0,
    "SpeakerHolePitch": 60.0,
    "SpeakerDepth": 33.5,
    "ReSpeakerLiteLength": 86.0,    # Seeed ReSpeaker Lite (107990273) XMOS XU316 2-Mic + 5W amp
    "ReSpeakerLiteWidth": 35.0,
    "ReSpeakerLiteHeight": 9.0,
    "ServoAdapterLength": 42.0,     # Waveshare Bus Servo Adapter (A) — drives ALL 7 SCS0009 servos!
    "ServoAdapterWidth": 33.0,
    "ServoAdapterHeight": 11.5,
    "SCS0009Length": 23.2,
    "SCS0009Width": 12.1,
    "SCS0009Height": 25.25,
    "SCS0009EarSpan": 32.5,
    "SCS0009EarPitch": 28.5,
    "HeadCrankLength": 25.0,        # Compact 25mm crank arm for 1.8x SCS0009 rated head torque margin
    "MatrixSize": 20.0,             # Adafruit 959 blue 8x8 matrix (20x20x5.9 mm)
    "MatrixDepth": 5.9,
    "BackpackWidth": 20.0,          # Adafruit 959 HT16K33 I2C backpack PCB (20x28x4.0 mm, 12x22 M2 holes)
    "BackpackHeight": 28.0,
    "BackpackDepth": 4.0,
    "Buck5VWidth": 45.0,            # RPishop TIB055 (TI TPS40057 fixed 5V 5A Pi 4 buck: 45x30x15 mm, ~EUR 5.10)
    "Buck5VHeight": 30.0,
    "Buck5VDepth": 15.0,
    "Buck6VWidth": 50.0,            # Hobbywing 5A UBEC (jumper-set 6.0V 5A/15A peak servo buck: 50x17x10 mm, ~EUR 11.59)
    "Buck6VHeight": 17.0,
    "Buck6VDepth": 10.0,
    "ServoHubLen": 44.0,            # 8-port 5264-3P passive serial bus servo hub (44x21x14 mm)
    "ServoHubWid": 21.0,
    "ServoHubDepth": 14.0,
    "CameraPCBWidth": 25.0,         # Original Pi Camera rev 1.3 (OV5647)
    "CameraPCBHeight": 24.0,
    "CameraPCBThick": 1.6,
    "CameraLensDia": 8.6,
    "IMULength": 21.2,              # GY-521 MPU-6050 6-axis IMU breakout (21.2x16.4 mm, I2C 0x68)
    "IMUWidth": 16.4,
    "IMUHeight": 4.5,
    "IMUHolePitch": 15.5,           # 2x M3 mounting holes (15.1-15.5 mm across GY-521 batches)
    "DiffuserThick": 0.8,           # Thin translucent eye diffuser lens
    # --- Prusa CORE One+ Build Volume (mm) ---
    "PrinterMaxX": 250.0,
    "PrinterMaxY": 220.0,
    "PrinterMaxZ": 270.0,
}


def mechanism_dz(scale: float, ref_neck_top_z: float = 186.0) -> float:
    """Vertical shift applied to the entire real-size Stewart mechanism so
    NeckCarrier seats flush inside the scaled head underside (ZERO stilts!)."""
    return (scale - 1.0) * ref_neck_top_z


def head_center_z(scale: float, ref_head_z: float = 229.5) -> float:
    """Head center Z in world coordinates. Since the head shell scales uniformly
    about the world Z origin (matching body scale), its center is ref_head_z * scale.
    Wait: shifting the head by mechanism_dz instead of scaling its Z-origin keeps
    the neck-to-head vertical offset 100% flush AND exact! Let's compute exact:
    If head scales uniformly about (0, 0, RefNeckTopZ) and translates up by
    mechanism_dz = (scale - 1.0) * RefNeckTopZ, then EVERY point (x, y, z) on the
    head maps to:
        x' = scale * x
        y' = scale * y
        z' = RefNeckTopZ + mechanism_dz + scale * (z - RefNeckTopZ)
           = scale * z  !!
    IDENTICAL to uniform scaling about the origin! And because NeckCarrier ALSO
    shifts up by mechanism_dz = (scale - 1.0) * RefNeckTopZ, the head underside
    at z_ref = RefNeckTopZ maps to scale * RefNeckTopZ = RefNeckTopZ + mechanism_dz,
    meaning NeckCarrier stays at the EXACT original flush seating depth inside
    the head for ANY ExteriorScale k!"""
    return ref_head_z * scale


class MasterParameters:
    """Live FreeCAD FeaturePython holding all master CAD parameters."""

    def __init__(self, obj, overrides=None):
        vals = dict(DEFAULT_PARAMS)
        if overrides:
            vals.update(overrides)
        for name, val in vals.items():
            if name in ("ExteriorScale", "YawLimitDeg"):
                obj.addProperty("App::PropertyFloat", name, "Master")
            else:
                obj.addProperty("App::PropertyDistance", name, "Master")
            setattr(obj, name, val)
        obj.addProperty("App::PropertyDistance", "MechanismDZ", "Derived")
        obj.addProperty("App::PropertyDistance", "BodySeamZ", "Derived")
        obj.addProperty("App::PropertyDistance", "HeadSeamX", "Derived")
        obj.addProperty("App::PropertyDistance", "HeadCenterZ", "Derived")
        obj.addProperty("App::PropertyString", "ProfileDataJSON", "Reference")
        obj.addProperty("App::PropertyString", "KinematicsDataJSON", "Reference")
        obj.ProfileDataJSON = "{}"
        obj.KinematicsDataJSON = "{}"
        obj.Proxy = self
        self._update_derived(obj)

    def _update_derived(self, obj):
        k = float(obj.ExteriorScale)
        if not (0.95 <= k <= 1.45):
            raise ValueError(f"ExteriorScale {k} outside safe range [0.95, 1.45]")
        wall = float(obj.ShellWall)
        if not (1.4 <= wall <= 4.5):
            raise ValueError(f"ShellWall {wall} outside printable range [1.4, 4.5]")
        obj.MechanismDZ = mechanism_dz(k, float(obj.RefNeckTopZ))
        obj.BodySeamZ = float(obj.BodySeamZRef) * k
        obj.HeadSeamX = float(obj.HeadSeamXRef) * k
        obj.HeadCenterZ = head_center_z(k, float(obj.RefHeadCenterZ))

    def execute(self, obj):
        self._update_derived(obj)

    def onChanged(self, obj, prop):
        if prop in ("ExteriorScale", "ShellWall", "RefNeckTopZ", "BodySeamZRef", "HeadSeamXRef", "RefHeadCenterZ",
                    "FootWall", "FootFloor", "FitClearance", "SeamClearance", "YawLimitDeg",
                    "IMULength", "IMUWidth", "IMUHeight", "IMUHolePitch"):
            try:
                self._update_derived(obj)
                # Propagate live parameter edits to every dependent part in the document!
                if obj.Document is not None:
                    for dep in obj.InList:
                        dep.touch()
            except Exception:
                pass

    def dumps(self):
        return None

    def loads(self, state):
        pass


def get_param(p_obj, name: str) -> float:
    return float(getattr(p_obj, name))
