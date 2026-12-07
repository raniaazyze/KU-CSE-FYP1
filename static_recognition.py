"""Load explicit per-lesson static recognition settings without changing the database."""
import json
import math
from pathlib import Path
from gesture_utils import (
    compare, apply_shape_checks, normalize, joint_angles, LandmarkError
)
PROFILE_PATH = Path(__file__).resolve().parent / 'recognition' / 'static_profiles.json'

def apply_number_7_checks(points, comparison, settings):
    # Reduce the ring angle's influence, while checking thumb–ring proximity.
    weight = settings["ring_weight"]
    limit = settings["thumb_ring_gap_limit"]

    if not 0 < weight <= 1 or not limit > 0:
        raise LandmarkError("Invalid number 7 recognition settings.")

    errors = dict(comparison["finger_errors"])
    errors["ring"] *= weight
    distance = max(errors.values())

    angle_score = round(max(
        0, 100 - comparison["slope"] * distance
    ))

    points = normalize(points)
    gap = math.sqrt(sum(
        (points[4][axis] - points[16][axis]) ** 2
        for axis in ("x", "y", "z")
    ))

    threshold = comparison["threshold"]
    proximity_passed = gap <= limit
    shape_score = math.floor(max(
        0, 100 - (100 - threshold) * gap / limit
    ))

    result = dict(comparison)
    result.update(
        unweighted_angle_score=comparison["score"],
        distance=distance,
        weighted_finger_errors=errors,
        angle_score=angle_score,
        shape_score=shape_score,
        shape_features={"thumb_ring_tip_gap": gap},
        shape_upper_limits={"thumb_ring_tip_gap": limit},
        shape_checks={"thumb_ring_tip_gap": proximity_passed},
        ring_weight=weight,
        score=min(angle_score, shape_score),
    )
    result["passed"] = (
        proximity_passed and result["score"] >= threshold
    )
    return result

def finger_cross_ratio(points, tips=(8, 12), bases=(5, 9)):
    """How far two fingertips have swapped sides relative to their knuckles.

    Offsets are measured across the palm (perpendicular to the wrist-to-middle-knuckle
    direction). The tip separation is divided by the knuckle separation, so the value is
    about +1 when the fingers are side by side in knuckle order (uncrossed), near 0 when
    the tips meet, and negative when they have crossed over. The sign convention cancels
    out for left and right hands. Hand size cancels too. No camera-view correction.
    """
    p = normalize(points)
    vx, vy = p[9]["x"], p[9]["y"]
    length_squared = vx * vx + vy * vy
    if length_squared < 1e-8:
        raise LandmarkError("Palm direction is unclear. Face your palm toward the camera.")

    def lateral(index):
        return (p[index]["x"] * -vy + p[index]["y"] * vx) / length_squared

    base_separation = lateral(bases[0]) - lateral(bases[1])
    if abs(base_separation) < 0.05:
        raise LandmarkError("Finger bases are too close to measure. Face your palm toward the camera.")
    return (lateral(tips[0]) - lateral(tips[1])) / base_separation


def apply_finger_cross_check(points, comparison, settings):
    """Require the crossing ratio to stay within limits: at most maximum_ratio (crossed, for R)
    and/or at least minimum_ratio (uncrossed, for U and V)."""
    maximum = settings.get("maximum_ratio")
    minimum = settings.get("minimum_ratio")
    tips = settings.get("tip_landmarks", [8, 12])
    bases = settings.get("base_landmarks", [5, 9])
    for pair in (tips, bases):
        if (not isinstance(pair, list) or len(pair) != 2 or pair[0] == pair[1]
                or any(isinstance(i, bool) or not isinstance(i, int) or not 0 <= i <= 20
                       for i in pair)):
            raise LandmarkError("Invalid finger cross settings.")
    limits = [v for v in (maximum, minimum) if v is not None]
    if (not limits or any(isinstance(v, bool) or not isinstance(v, (int, float))
                          or not math.isfinite(v) for v in limits)
            or (maximum is not None and minimum is not None and minimum > maximum)):
        raise LandmarkError("Invalid finger cross settings.")

    ratio = finger_cross_ratio(points, tips, bases)
    crossed = ((maximum is None or ratio <= maximum)
               and (minimum is None or ratio >= minimum))
    result = dict(comparison)
    result.update(
        angle_score=comparison["score"],
        cross_ratio=ratio,
        cross_check_passed=crossed,
    )
    if maximum is not None:
        result["cross_maximum_ratio"] = maximum
    if minimum is not None:
        result["cross_minimum_ratio"] = minimum
    if not crossed:
        result["score"] = min(result["score"], max(0, math.ceil(result["threshold"]) - 1))
    result["passed"] = comparison["passed"] and crossed
    return result


def apply_tip_contact_check(points, comparison, settings):
    """Check fingertip proximity using the profile's coordinate axes."""
    tips = settings.get("landmarks")
    limit = settings.get("upper_limit")
    lower = settings.get("lower_limit")
    axes = settings.get("coordinate_axes", ["x", "y", "z"])

    def valid_limit(value):
        return (not isinstance(value, bool) and isinstance(value, (int, float))
                and math.isfinite(value) and value > 0)

    if (not isinstance(tips, list) or len(tips) != 2
            or tips[0] == tips[1]
            or any(isinstance(t, bool) or not isinstance(t, int)
                   or not 0 <= t <= 20 for t in tips)
            or (limit is None and lower is None)
            or (limit is not None and not valid_limit(limit))
            or (lower is not None and not valid_limit(lower))
            or (limit is not None and lower is not None and lower > limit)
            or axes not in (["x", "y"], ["x", "y", "z"])):
        raise LandmarkError("Invalid tip contact settings.")

    normalized = normalize(points)

    def distance(a, b):
        return math.sqrt(sum(
            (normalized[a][axis] - normalized[b][axis]) ** 2
            for axis in axes
        ))

    palm = distance(0, 9)
    if palm < 1e-6:
        raise LandmarkError(
            "Palm measurement is too small. Show your whole hand."
        )

    gap = distance(tips[0], tips[1]) / palm
    name = settings.get("name") or "tip_gap"
    threshold = comparison["threshold"]
    contact_passed = ((limit is None or gap <= limit)
                      and (lower is None or gap >= lower))

    # At a limit the supplementary score equals the threshold; beyond it, lower.
    ratios = []
    if limit is not None:
        ratios.append(gap / limit)
    if lower is not None:
        ratios.append(lower / max(gap, 1e-12))
    shape_score = math.floor(max(
        0, 100 - (100 - threshold) * max(ratios)
    ))

    result = dict(comparison)
    result.update(
        angle_score=comparison["score"],
        shape_score=shape_score,
        shape_features={name: gap},
        shape_checks={name: contact_passed},
        score=min(comparison["score"], shape_score),
    )
    if limit is not None:
        result["shape_upper_limits"] = {name: limit}
    if lower is not None:
        result["shape_lower_limits"] = {name: lower}

    if "coordinate_axes" in settings:
        result["contact_coordinate_axes"] = axes

    result["passed"] = (
        comparison["passed"]
        and contact_passed
        and result["score"] >= threshold
    )
    return result

def apply_tip_opening_check(points, comparison, settings):
    """Check the fingertip opening for the C development profile."""
    tips = settings.get("landmarks")
    limit = settings.get("lower_limit")
    mean_limit = settings.get("mean_opening_lower_limit")

    if (not isinstance(tips, list) or len(tips) != 2
            or tips[0] == tips[1]
            or any(isinstance(t, bool) or not isinstance(t, int)
                   or not 0 <= t <= 20 for t in tips)
            or isinstance(limit, bool)
            or not isinstance(limit, (int, float))
            or not math.isfinite(limit) or limit <= 0):
        raise LandmarkError("Invalid tip opening settings.")

    if mean_limit is not None:
        if (isinstance(mean_limit, bool)
                or not isinstance(mean_limit, (int, float))
                or not math.isfinite(mean_limit)
                or mean_limit <= 0):
            raise LandmarkError("Invalid mean opening setting.")

    normalized = normalize(points)

    def distance(a, b):
        return math.sqrt(sum(
            (normalized[a][axis] - normalized[b][axis]) ** 2
            for axis in ("x", "y", "z")
        ))

    threshold = comparison["threshold"]

    def opening_score(gap, minimum):
        if gap <= 0:
            return 0
        return math.floor(max(
            0, 100 - (100 - threshold) * minimum / gap
        ))

    name = settings.get("name") or "tip_opening_gap"
    gap = distance(tips[0], tips[1])

    features = {name: gap}
    limits = {name: limit}
    checks = {name: gap >= limit}
    shape_score = opening_score(gap, limit)

    if mean_limit is not None:
        mean_gap = sum(
            distance(4, tip) for tip in (8, 12, 16, 20)
        ) / 4

        mean_name = "thumb_four_finger_mean_gap"
        features[mean_name] = mean_gap
        limits[mean_name] = mean_limit
        checks[mean_name] = mean_gap >= mean_limit
        shape_score = min(
            shape_score, opening_score(mean_gap, mean_limit)
        )

    result = dict(comparison)
    result.update(
        angle_score=comparison["score"],
        shape_score=shape_score,
        shape_features=features,
        shape_lower_limits=limits,
        shape_checks=checks,
        score=min(comparison["score"], shape_score),
    )
    result["passed"] = (
        comparison["passed"]
        and all(checks.values())
        and result["score"] >= threshold
    )
    return result

def apply_index_extension_check(points, comparison, settings):
    """Require an extended index finger for the D pilot."""
    minimum = settings.get("minimum_angle")

    if (isinstance(minimum, bool)
            or not isinstance(minimum, (int, float))
            or not math.isfinite(minimum)
            or not 0 < minimum <= 180):
        raise LandmarkError("Invalid index extension setting.")

    # Angle at the index PIP joint: landmarks 5, 6 and 7.
    angle = joint_angles(points)[2]
    extended = angle >= minimum

    result = dict(comparison)
    result.update(
        index_pip_angle=angle,
        index_minimum_angle=minimum,
        index_extension_passed=extended,
    )

    if not extended:
        result["score"] = min(
            result["score"], max(0, math.ceil(result["threshold"]) - 1)
        )

    result["passed"] = comparison["passed"] and extended
    return result

def apply_e_thumb_position_check(points, comparison, settings):
    """Check thumb placement along the wrist-to-middle-knuckle direction."""
    maximum = settings.get("maximum_offset")

    if (isinstance(maximum, bool)
            or not isinstance(maximum, (int, float))
            or not math.isfinite(maximum)):
        raise LandmarkError("Invalid E thumb-position setting.")

    points = normalize(points)

    # Use the palm direction instead of the screen's vertical direction.
    palm_x = points[9]["x"] - points[0]["x"]
    palm_y = points[9]["y"] - points[0]["y"]
    palm_squared = palm_x ** 2 + palm_y ** 2

    if palm_squared < 1e-8:
        raise LandmarkError("Show your palm more clearly to the camera.")

    def position(index):
        return (
            (points[index]["x"] - points[0]["x"]) * palm_x
            + (points[index]["y"] - points[0]["y"]) * palm_y
        ) / palm_squared

    fingertip_position = sum(
        position(index) for index in (8, 12, 16, 20)
    ) / 4

    offset = position(4) - fingertip_position
    placement_passed = offset <= maximum

    result = dict(comparison)
    result.update(
        angle_score=comparison["score"],
        e_thumb_offset=offset,
        e_thumb_maximum_offset=maximum,
        e_thumb_position_passed=placement_passed,
    )

    if not placement_passed:
        result["score"] = min(
            result["score"],
            max(0, math.ceil(result["threshold"]) - 1),
        )

    result["passed"] = comparison["passed"] and placement_passed
    return result

def apply_g_direction_check(points, comparison, settings):
    """Require a sideways index direction relative to the palm in image space."""
    maximum = settings.get("maximum_absolute_cosine")
    if (isinstance(maximum, bool)
            or not isinstance(maximum, (int, float))
            or not math.isfinite(maximum) or not 0 < maximum < 1):
        raise LandmarkError("Invalid G direction setting.")

    minimum_parallel = settings.get("minimum_thumb_index_cosine")
    if minimum_parallel is not None and (
            isinstance(minimum_parallel, bool)
            or not isinstance(minimum_parallel, (int, float))
            or not math.isfinite(minimum_parallel)
            or not -1 <= minimum_parallel <= 1):
        raise LandmarkError("Invalid G thumb-index direction setting.")

    points = normalize(points)
    palm = [points[9][axis] - points[0][axis] for axis in ("x", "y")]
    index = [points[8][axis] - points[5][axis] for axis in ("x", "y")]
    denominator = math.sqrt(sum(v * v for v in palm) * sum(v * v for v in index))
    if denominator < 1e-8:
        raise LandmarkError("Show the palm and index finger clearly to the camera.")

    cosine = sum(a * b for a, b in zip(palm, index)) / denominator
    sideways = abs(cosine) <= maximum
    result = dict(comparison)
    result.update(
        g_index_palm_cosine=cosine,
        g_maximum_absolute_cosine=maximum,
        g_direction_passed=sideways,
    )
    parallel_passed = True
    if minimum_parallel is not None:
        thumb = [points[4][axis] - points[2][axis] for axis in ("x", "y")]
        parallel_denominator = math.sqrt(
            sum(v * v for v in thumb) * sum(v * v for v in index)
        )
        if parallel_denominator < 1e-8:
            raise LandmarkError("Show the thumb and index finger clearly to the camera.")
        parallel_cosine = sum(a * b for a, b in zip(thumb, index)) / parallel_denominator
        parallel_cosine = max(-1.0, min(1.0, parallel_cosine))
        parallel_passed = parallel_cosine >= minimum_parallel
        result.update(
            g_thumb_index_cosine=parallel_cosine,
            g_minimum_thumb_index_cosine=minimum_parallel,
            g_thumb_index_parallel_passed=parallel_passed,
        )

    if not sideways or not parallel_passed:
        result["score"] = min(
            result["score"], max(0, math.ceil(result["threshold"]) - 1)
        )
    result["passed"] = comparison["passed"] and sideways and parallel_passed
    return result

def apply_h_thumb_check(points, comparison, settings):
    limit = settings.get("upper_limit")
    minimum = settings.get("minimum_extended_angle", 160)
    weight = settings.get("curled_finger_weight", 1)
    curl_maximum = settings.get("maximum_curled_angle", 140)

    values = (limit, minimum, weight, curl_maximum)
    if any(
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        for value in values
    ):
        raise LandmarkError("Invalid H recognition settings.")

    if not (
        limit > 0
        and 0 < minimum <= 180
        and 0 < weight <= 1
        and 0 < curl_maximum < minimum
    ):
        raise LandmarkError("Invalid H recognition limits.")

    angles = joint_angles(points)

    fingers_extended = (
        angles[2] >= minimum and angles[4] >= minimum
    )
    fingers_curled = (
        angles[6] <= curl_maximum
        and angles[8] <= curl_maximum
    )

    normalized = normalize(points)
    gap = math.sqrt(sum(
        (normalized[4][axis] - normalized[17][axis]) ** 2
        for axis in ("x", "y", "z")
    ))
    tucked = gap <= limit

    horizontal_components = []
    for base, tip in ((5, 8), (9, 12)):
        dx = normalized[tip]["x"] - normalized[base]["x"]
        dy = normalized[tip]["y"] - normalized[base]["y"]
        length = math.hypot(dx, dy)

        if length < 1e-8:
            raise LandmarkError(
                "Show both extended fingers clearly to the camera."
            )

        horizontal_components.append(abs(dx) / length)

    sideways = min(horizontal_components) >= 0.75

    errors = dict(comparison["finger_errors"])
    errors["ring"] *= weight
    errors["little"] *= weight
    distance = max(errors.values())

    angle_score = round(max(
        0, 100 - comparison["slope"] * distance
    ))

    checks_passed = (
        tucked and fingers_extended and fingers_curled and sideways
    )

    result = dict(comparison)
    result.update(
        unweighted_angle_score=comparison["score"],
        unweighted_distance=comparison["distance"],
        weighted_finger_errors=errors,
        distance=distance,
        angle_score=angle_score,
        score=angle_score,
        h_curled_finger_weight=weight,
        h_index_pip_angle=angles[2],
        h_middle_pip_angle=angles[4],
        h_ring_pip_angle=angles[6],
        h_little_pip_angle=angles[8],
        h_minimum_extended_angle=minimum,
        h_maximum_curled_angle=curl_maximum,
        h_fingers_extended=fingers_extended,
        h_fingers_curled=fingers_curled,
        h_thumb_to_little_base=gap,
        h_thumb_upper_limit=limit,
        h_thumb_position_passed=tucked,
        h_horizontal_components=horizontal_components,
        h_minimum_horizontal_component=0.75,
        h_sideways_passed=sideways,
    )

    if not checks_passed:
        result["score"] = min(
            angle_score,
            max(0, math.ceil(comparison["threshold"]) - 1),
        )

    result["passed"] = (
        checks_passed and result["score"] >= comparison["threshold"]
    )
    return result

def apply_k_checks(points, comparison, settings):
    weight = settings.get("finger_weight")
    gap_limit = settings.get("thumb_middle_gap_limit")
    minimum_index = settings.get("minimum_index_angle")
    maximum_curled = settings.get("maximum_curled_angle")

    values = (weight, gap_limit, minimum_index, maximum_curled)
    if any(
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        for value in values
    ):
        raise LandmarkError("Invalid K recognition settings.")

    if not (
        0 < weight <= 1
        and gap_limit > 0
        and 0 < maximum_curled < minimum_index <= 180
    ):
        raise LandmarkError("Invalid K recognition limits.")

    angles = joint_angles(points)
    normalized = normalize(points)

    # Thumb tip (4) to middle-finger PIP joint (10).
    gap = math.sqrt(sum(
        (normalized[4][axis] - normalized[10][axis]) ** 2
        for axis in ("x", "y", "z")
    ))

    thumb_position_passed = gap <= gap_limit
    index_extended = angles[2] >= minimum_index
    fingers_curled = (
        angles[6] <= maximum_curled
        and angles[8] <= maximum_curled
    )

    errors = dict(comparison["finger_errors"])
    for finger in ("middle", "ring", "little"):
        errors[finger] *= weight

    distance = max(errors.values())
    angle_score = round(max(
        0, 100 - comparison["slope"] * distance
    ))

    checks_passed = (
        thumb_position_passed and index_extended and fingers_curled
    )

    result = dict(comparison)
    result.update(
        unweighted_angle_score=comparison["score"],
        unweighted_distance=comparison["distance"],
        weighted_finger_errors=errors,
        distance=distance,
        angle_score=angle_score,
        score=angle_score,
        k_finger_weight=weight,
        k_thumb_middle_gap=gap,
        k_thumb_middle_gap_limit=gap_limit,
        k_thumb_position_passed=thumb_position_passed,
        k_index_pip_angle=angles[2],
        k_index_extended=index_extended,
        k_ring_pip_angle=angles[6],
        k_little_pip_angle=angles[8],
        k_fingers_curled=fingers_curled,
    )

    if not checks_passed:
        result["score"] = min(
            angle_score,
            max(0, math.ceil(comparison["threshold"]) - 1),
        )

    result["passed"] = (
        checks_passed and result["score"] >= comparison["threshold"]
    )
    return result

def apply_l_checks(points, comparison, settings):
    """Allow folded-finger variation while preserving the L hand shape."""
    names = ("curled_finger_weight", "minimum_index_angle",
             "maximum_curled_angle", "minimum_thumb_angle")
    values = [settings.get(name) for name in names]
    if any(isinstance(v, bool) or not isinstance(v, (int, float))
           or not math.isfinite(v) for v in values):
        raise LandmarkError("Invalid L recognition settings.")
    weight, minimum_index, maximum_curled, minimum_thumb = values
    if not (0 < weight <= 1 and 0 < maximum_curled < minimum_index <= 180
            and 0 < minimum_thumb <= 180):
        raise LandmarkError("Invalid L recognition limits.")

    angles = joint_angles(points)
    checks = {
        "index_extended": angles[2] >= minimum_index,
        "thumb_extended": angles[0] >= minimum_thumb,
        "middle_curled": angles[4] <= maximum_curled,
        "ring_curled": angles[6] <= maximum_curled,
        "little_curled": angles[8] <= maximum_curled,
    }
    errors = dict(comparison["finger_errors"])
    for finger in ("middle", "ring", "little"):
        errors[finger] *= weight
    distance = max(errors.values())
    score = round(max(0, 100 - comparison["slope"] * distance))
    if not all(checks.values()):
        score = min(score, max(0, math.ceil(comparison["threshold"]) - 1))
    result = dict(comparison)
    result.update(
        unweighted_angle_score=comparison["score"],
        unweighted_distance=comparison["distance"],
        weighted_finger_errors=errors,
        distance=distance, angle_score=round(max(
            0, 100 - comparison["slope"] * distance)),
        l_checks=checks, l_curled_finger_weight=weight,
        score=score,
        passed=all(checks.values()) and score >= comparison["threshold"],
    )
    return result

def apply_m_checks(points, comparison, settings):
    """Development checks for thumb placement in a front-facing M pose."""
    upper = settings.get("maximum_thumb_ring_pip_offset")
    lower = settings.get("minimum_thumb_middle_depth_offset")
    if any(isinstance(v, bool) or not isinstance(v, (int, float))
           or not math.isfinite(v) for v in (upper, lower)):
        raise LandmarkError("Invalid M recognition settings.")
    p = normalize(points)
    vx, vy = p[9]["x"], p[9]["y"]
    length_squared = vx * vx + vy * vy
    if length_squared < 1e-8:
        raise LandmarkError("Palm direction is unclear. Face your palm toward the camera.")
    offset = ((p[4]["x"] - p[14]["x"]) * vx
              + (p[4]["y"] - p[14]["y"]) * vy) / length_squared
    depth = p[4]["z"] - p[12]["z"]
    checks = {
        "thumb_ring_position": offset <= upper,
        "thumb_behind_middle_tip": depth >= lower,
    }
    result = dict(comparison)
    result.update(
        angle_score=comparison["score"],
        m_thumb_ring_pip_offset=offset,
        m_maximum_thumb_ring_pip_offset=upper,
        m_thumb_middle_depth_offset=depth,
        m_minimum_thumb_middle_depth_offset=lower,
        m_checks=checks,
    )
    if not all(checks.values()):
        result["score"] = min(result["score"], max(
            0, math.ceil(comparison["threshold"]) - 1))
    result["passed"] = (comparison["passed"] and all(checks.values())
                        and result["score"] >= comparison["threshold"])
    return result

def apply_number_6_checks(points, comparison, settings):
    weight = settings.get("little_weight")
    minimum = settings.get("minimum_extended_angle")
    if any(isinstance(v, bool) or not isinstance(v, (int, float))
           or not math.isfinite(v) for v in (weight, minimum)):
        raise LandmarkError("Invalid number 6 recognition settings.")
    if not (0 < weight <= 1 and 0 < minimum <= 180):
        raise LandmarkError("Invalid number 6 recognition limits.")
    angles = joint_angles(points)
    checks = {name: angles[i] >= minimum for name, i in
              (("index_extended", 2), ("middle_extended", 4), ("ring_extended", 6))}
    errors = dict(comparison["finger_errors"])
    errors["little"] *= weight
    distance = max(errors.values())
    angle_score = round(max(0, 100 - comparison["slope"] * distance))
    score = angle_score
    if not all(checks.values()):
        score = min(score, max(0, math.ceil(comparison["threshold"]) - 1))
    result = dict(comparison)
    result.update(
        unweighted_angle_score=comparison["score"],
        unweighted_distance=comparison["distance"],
        weighted_finger_errors=errors, distance=distance,
        angle_score=angle_score, score=score,
        number_6_checks=checks, little_weight=weight,
        passed=all(checks.values()) and score >= comparison["threshold"],
    )
    return result

def compare_lesson(user_landmarks, reference_data, lesson_id, sign_name, request_data):
    # This file is required so a missing installation cannot silently use old scoring.
    with PROFILE_PATH.open(encoding='utf-8') as source:
        document = json.load(source)
    if document.get('schema_version') != 1 or not isinstance(document.get('lessons'), dict):
        raise LandmarkError('Invalid static recognition settings file.')
    profile = document['lessons'].get(str(lesson_id))
    if profile and profile.get('enabled') is True:
        if profile.get('sign_name') != sign_name:
            raise LandmarkError('Lesson name does not match its recognition profile. Check the lesson ID.')
        if profile.get('method') != 'angles':
            raise LandmarkError('This pilot requires an angles profile.')
        angles = profile.get('reference', {}).get('angles')
        if (not isinstance(angles, list) or len(angles) != 10
                or any(isinstance(v, bool) or not isinstance(v, (int, float))
                       or not math.isfinite(v) or not 0 <= v <= 180 for v in angles)):
            raise LandmarkError('The recognition profile must contain ten finite joint angles.')
        # Configured lessons use server-owned settings, even if an old browser sends "original".
        result = compare(user_landmarks, {'angles': angles}, 'angles',
                         profile['slope'], profile['threshold'])
        alternatives = profile.get("alternative_references", [])

        if not isinstance(alternatives, list):
            raise LandmarkError("Alternative references must be a list.")

        if alternatives:
            if sign_name != "E":
                raise LandmarkError("Invalid E alternative references.")

            candidates = [result]

            for reference in alternatives:
                if not isinstance(reference, dict):
                    raise LandmarkError("Invalid alternative reference.")
                extra_angles = reference.get("angles")

                if (not isinstance(extra_angles, list)
                        or len(extra_angles) != 10
                        or any(
                            isinstance(value, bool)
                            or not isinstance(value, (int, float))
                            or not math.isfinite(value)
                            or not 0 <= value <= 180
                            for value in extra_angles
                        )):
                    raise LandmarkError("Invalid alternative joint angles.")

                candidate = compare(
                    user_landmarks,
                    {"angles": extra_angles},
                    "angles",
                    profile["slope"],
                    profile["threshold"],
                )
                candidates.append(candidate)

            selected = max(
                range(len(candidates)),
                key=lambda index: candidates[index]["score"],
            )
            result = candidates[selected]
            result["selected_reference_index"] = selected
            result["reference_template_count"] = len(candidates)
        number_6 = profile.get("number_6_checks", {})
        if number_6.get("enabled") is True:
            if sign_name != "6":
                raise LandmarkError("Number 6 checks require sign name 6.")
            if profile.get("shape_checks", {}).get("enabled") is not True:
                raise LandmarkError("Number 6 requires its fingertip proximity checks.")
            result = apply_number_6_checks(user_landmarks, result, number_6)

        number_7 = profile.get("number_7_checks", {})
        if number_7.get("enabled") is True:
            if sign_name != "7":
                raise LandmarkError("Number 7 checks require sign name 7.")
            result = apply_number_7_checks(
                user_landmarks, result, number_7
            )
        index_check = profile.get("index_extension_check", {})
        if index_check.get("enabled") is True:
            result = apply_index_extension_check(
                user_landmarks, result, index_check
            )
        tip_contact = profile.get("tip_contact_check", {})
        if tip_contact.get("enabled") is True:
            result = apply_tip_contact_check(user_landmarks, result, tip_contact)
        tip_opening = profile.get("tip_opening_check", {})
        if tip_opening.get("enabled") is True:
            result = apply_tip_opening_check(
                user_landmarks, result, tip_opening
            )
        if profile.get('shape_checks', {}).get('enabled') is True:
            result = apply_shape_checks(user_landmarks, result, profile['shape_checks'])
        cross_check = profile.get("finger_cross_check", {})
        if cross_check.get("enabled") is True:
            result = apply_finger_cross_check(user_landmarks, result, cross_check)
        e_check = profile.get("e_thumb_position_check", {})
        if e_check.get("enabled") is True:
            if sign_name != "E":
                raise LandmarkError("E thumb checks require sign name E.")
            result = apply_e_thumb_position_check(
                user_landmarks, result, e_check
            )
        g_check = profile.get("g_direction_check", {})
        if g_check.get("enabled") is True:
            if sign_name != "G":
                raise LandmarkError("G direction checks require sign name G.")
            result = apply_g_direction_check(user_landmarks, result, g_check)
        h_check = profile.get("h_thumb_position_check", {})
        if h_check.get("enabled") is True:
            if sign_name != "H":
                raise LandmarkError(
                    "H thumb checks require sign name H."
                )
            result = apply_h_thumb_check(
                user_landmarks, result, h_check
            )

        k_check = profile.get("k_checks", {})
        if k_check.get("enabled") is True:
            if sign_name != "K":
                raise LandmarkError(
                    "K checks require sign name K."
                )
            result = apply_k_checks(
                user_landmarks, result, k_check
            )

        l_check = profile.get("l_checks", {})
        if l_check.get("enabled") is True:
            if sign_name != "L":
                raise LandmarkError("L checks require sign name L.")
            result = apply_l_checks(user_landmarks, result, l_check)

        m_check = profile.get("m_checks", {})
        if m_check.get("enabled") is True:
            if sign_name != "M":
                raise LandmarkError("M checks require sign name M.")
            result = apply_m_checks(user_landmarks, result, m_check)

        result.update(reference_source=('configured_single_angles'
                                        if profile['reference'].get('reference_method') == 'single_capture_joint_angles'
                                        else 'configured_average_angles'),
                      reference_hand=profile.get('reference_hand'),
                      reference_capture_count=profile.get('capture_count'),
                      recognition_scope=profile.get('evaluation_scope'))
        return result
    method = request_data.get('method', 'original')
    slope = request_data.get('slope', {'original': 300, 'normalized': 30, 'angles': 1}.get(method, 300))
    result = compare(user_landmarks, reference_data['landmarks'], method,
                     slope, request_data.get('threshold', 70))
    result['reference_source'] = 'database_landmarks'
    return result
