"""Local joint choreography. Absolute t and elapsed action age are in seconds."""
from math import cos, sin, pi, tau, isfinite
WAVE_SECONDS = 1.65

def angles(t, walking=False, wave_age=None, speaking=False, safe_blade=False):
    """Local clockwise degrees, in canvas coordinates. No root warp."""
    breath = sin(tau*t/3.4)
    tilt = sin(tau*t/4.6)
    pulse = sin(tau*t/1.2)
    bend = cos(tau*t/1.2)
    result = dict(torso=1.55 * breath, head=-2.6 * tilt,
                  left_upper_arm=2.3 + 2 * breath, right_upper_arm=-2.3 - 2 * breath,
                  left_forearm=2.6 + 1.7 * tilt, right_forearm=-2.6 - 1.7 * tilt,
                  left_thigh=0., right_thigh=0., left_shin=0., right_shin=0.)
    if walking:
        result.update(torso=2.6 * pulse, head=-2 * pulse + 1.3 * cos(tau*t/.6),
                      left_upper_arm=-14 * pulse, right_upper_arm=14 * pulse,
                      left_forearm=-5 - 3 * bend, right_forearm=-5 + 3 * bend,
                      left_thigh=16 * pulse, right_thigh=-16 * pulse,
                      left_shin=15 * max(0., bend)**2, right_shin=15 * max(0., -bend)**2)
    if speaking:
        result["head"] += 3.7 * sin(14 * t)
        result["left_forearm"] += 8 + 5 * sin(6 * t)
    if wave_age is not None and 0 <= wave_age < WAVE_SECONDS:
        p = wave_age / WAVE_SECONDS
        ramp = min(1., p*4, (1-p)*4)
        ramp = ramp*ramp*(3-2*ramp)
        upper = -64 if safe_blade else -68
        lower = 43 + 20 * sin(tau*3*p) if safe_blade else -68 + 23 * sin(tau*3*p)
        for joint, angle in (("right_upper_arm", upper), ("right_forearm", lower),
                             ("torso", 4), ("head", -7 + 4 * sin(tau*2*p))):
            result[joint] += (angle-result[joint])*ramp
    return result


DURATIONS = dict(idle=0., look=2.8, wave=WAVE_SECONDS, nod=.96, shy=2.1,
                 guard=2.4, battle=2.15, slash=1.32, sheath=2.4, rest=6.,
                 pat=1.35, drag=1.1, click=.78, turn=.58)


def duration(action):
    return DURATIONS.get(action, 0.)


def _num(value, fallback=0.):
    if isinstance(value, (int, float)) and isfinite(value):
        return float(value)
    return fallback


def _ease(x):
    u = min(1., max(0., x))
    return u*u*(3.-2.*u)


def _phase(action, age):
    d = duration(action)
    if d <= 0 or age < 0:
        return 0., 0.
    p = min(1., age/d)
    # A held drag ends on release. Rest can repeat without an angular jump.
    if action == 'drag':
        return age/d, _ease(age/.16)
    return p, _ease(p*4.2) * _ease((1.-p)*3.8)


def _style(emotion):
    return {'开心':1.16, '难过':.61, '警觉':.83, '生气':1.04,
            '害羞':.76, '疑惑':.88, '困倦':.52}.get(emotion,1.)


def pose(t, walking=False, wave_age=None, speaking=False, action='idle',
         age=0., intensity=1., emotion='平静', *, safe_blade=True):
    """10 clockwise angles. Negative right shoulder angles raise the outer arm."""
    t, age = _num(t), _num(age)
    m = min(1.,max(0.,_num(intensity,1.)))
    p, ramp = _phase(action,age)
    b = tau*t/3.8
    mood = _style(emotion)
    breath = sin(b) - .12*sin(2*b)
    # The forearms follow the shoulders by a fraction of the breathing cycle.
    a = angles(t)
    a.update(torso=mood*(1.2*breath+.32*sin(.7*t)),
             head=mood*(-2.3*sin(b-.51)+1.33*sin(1.09*t)),
             left_upper_arm=1.4+1.6*mood*sin(b-.34),
             right_upper_arm=-1.4-1.7*mood*sin(b-.28),
             left_forearm=2.8*mood*sin(b-.65),right_forearm=-2.9*mood*sin(b-.71))
    a["head"] += m*{'难过':5.,'害羞':4.,'疑惑':-7.,'警觉':-3.,'困倦':6.,
                    '开心':-2.,'生气':2.5}.get(emotion,0.)
    if walking:
        # One leg flexes while the other supports weight. Shorten swing time
        # near the toe-off, delay the elbows behind the contralateral hips.
        phase = tau*t/1.2
        swing = sin(phase)-.065*sin(3*phase)
        lift = cos(phase-.15)
        a.update(left_thigh=11.8*swing, right_thigh=-11.8*swing,
                 left_shin=13.8*max(0.,lift)**2, right_shin=13.8*max(0.,-lift)**2,
                 left_upper_arm=-10.7*sin(phase-.14),right_upper_arm=10.7*sin(phase-.14),
                 left_forearm=-3.-3.4*sin(phase-.61),right_forearm=-3.+3.4*sin(phase-.61),
                 torso=2.45*sin(phase+.22)+.5*breath)
        a["head"] += -1.8*sin(phase+.17)+1.06*cos(2*phase-.25)
    if speaking:
        # A slower phrase envelope interrupts the quicker head accents.
        phrase = .58+.42*sin(3.5*t+.7)
        a["head"] += mood*(3.1*sin(11*t)*phrase+1.3*sin(5.2*t))
        a["left_forearm"] += mood*(7+5.2*sin(5.4*t-.36))*phrase
        a["left_upper_arm"] -= 4.2*phrase
    f = ramp*m
    def blend(**targets):
        for name, angle in targets.items():
            a[name] += f*(angle-a[name])
    if action=='look':
        blend(head=-12*cos(pi*p), torso=-3.8*cos(pi*p-.35), left_forearm=5.)
    elif action=='nod':
        blend(head=10*sin(tau*p-.56)+5, torso=2.4*sin(pi*p), right_forearm=3.)
    elif action=='shy':
        blend(head=10+2*sin(tau*p),torso=3.,left_upper_arm=-5.,left_forearm=-14.,
              right_upper_arm=5.,right_forearm=6.)
    elif action=='guard':
        blend(head=-6.5+2.8*sin(tau*p),torso=-3.,right_upper_arm=-24.,
              right_forearm=23.,left_upper_arm=6.,left_forearm=-11.)
    elif action=='battle':
        pulse = sin(tau*2*p)
        blend(torso=4.+1.3*pulse, head=-7., right_upper_arm=-34.+5*pulse,
              right_forearm=30.-4*pulse, left_upper_arm=10.,left_forearm=-17.,
              left_thigh=6.,right_thigh=-6.,left_shin=5.,right_shin=5.)
    elif action=='slash':
        # Raise outward, follow through, then let the wrist settle separately.
        cut = _ease((p-.31)/.24)
        wrist = _ease((p-.38)/.22)
        blend(torso=-4.+9.*cut, head=-3.+6.*cut, left_upper_arm=-6.+13*cut,
              left_forearm=9.-22*cut, right_upper_arm=-56.+79*cut,
              right_forearm=48.-26*wrist+5*sin(tau*p), left_thigh=5.*cut,
              right_thigh=-6.*cut, right_shin=6.*cut)
    elif action in ('rest','sheath'):
        blend(torso=2.8+1.3*breath,head=(10. if action=='rest' else 6.)+2*sin(b-.3),
              right_upper_arm=19.,right_forearm=42.,left_upper_arm=-8.,left_forearm=11.,
              left_thigh=-3.,right_thigh=3.)
    elif action=='pat':
        blend(head=8+4.4*sin(4*pi*p),torso=2.3*sin(tau*p),left_forearm=8.,
              right_upper_arm=-6.,right_forearm=8.)
    elif action=='drag':
        pendulum = sin(11*age)
        blend(head=-6.*sin(11*age-.4),torso=4.*pendulum,left_upper_arm=12.*pendulum,
              right_upper_arm=-18.-9.*pendulum,right_forearm=17.+12.*pendulum,
              left_thigh=9.*pendulum,right_thigh=-9.*pendulum,
              left_shin=7.+6*sin(11*age-.6),right_shin=7.-6*sin(11*age-.6))
    elif action in ('click','turn'):
        twist=sin(tau*p)
        blend(head=-8.*twist,torso=4.6*twist,right_upper_arm=-14.,right_forearm=12.,
              left_upper_arm=8.,left_forearm=-7.,left_shin=6.,right_shin=5.)
    wa = age if action=='wave' and wave_age is None else _num(wave_age,-1.)
    if 0<=wa<WAVE_SECONDS:
        phase=wa/WAVE_SECONDS
        f=_ease(4*phase)*_ease(4*(1.-phase))*m
        shoulder=-64. if safe_blade else -68.
        wrist=43.+19.*sin(tau*3*phase) if safe_blade else -68.+23.*sin(tau*3*phase)
        blend(right_upper_arm=shoulder, right_forearm=wrist,torso=4.,
              head=-7.+4.*sin(tau*2*phase))
    return a


def offset(t,walking=False,action='idle',age=0.):
    """Add to the canvas item, never accumulate this offset on the window."""
    t,age=_num(t),_num(age)
    phase=tau*t/1.2
    p,f=_phase(action,age)
    dx,dy=(2.3*sin(phase+.4),-3.15*sin(phase-.18)**2) if walking else (0.,-.65*sin(tau*t/3.8))
    if action=='drag':
        dx+=f*2.4*sin(11*age)
    elif action=='slash':
        dx+=f*(7*_ease((p-.31)/.24)-3.)
    elif action=='turn':
        dx+=f*2.4*sin(tau*p)
    dy+=f*{'click':-3.5,'pat':2.2,'shy':2.1,'battle':2.6,'rest':2.,'turn':1.7}.get(action,0.)
    return dx,dy


