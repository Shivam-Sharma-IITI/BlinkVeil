"""Regressions for BlinkVeil 2.0. No downloaded models or private recordings."""
import json
import unittest
from unittest.mock import patch
from pathlib import Path

import numpy as np

import engine
import exposure
import residual
from context_model import contextual

ROOT = Path(__file__).resolve().parents[1]
TRIAL = ROOT/"static"/"trials"/"scroll-4-6"


def quiet(*a):
    pass


def graph(accounts):
    groups={entry:f"g{i}" for i,entry in enumerate(accounts)}
    masks=[dict(group=g,first=i*48) for i,g in enumerate(groups.values())]
    return exposure.links(groups,masks)


class Identity(unittest.TestCase):
    def test_four_screens_without_address(self):
        cases=[("person","Mira Sen"),("organization","Solara"),
               ("identifier","EMP-4821"),("login","solara/mira.4821")]
        links=graph(cases)
        self.assertEqual({x['rule'] for x in links},{"name-login","work-login","digits-login"})
        self.assertTrue(all(x['groups'][1]=='g3' for x in links))
        self.assertFalse(any(part in json.dumps(links).lower() for part in ['mira','solara','4821']))

    def test_shared_handle_ambiguous_name_and_shared_domain(self):
        self.assertEqual(graph([('person','Mira Sen'),('person','Mira Rao'),('email','mira@inbox.test')]),[])
        self.assertEqual(graph([('person','Miranda Lee'),('email','mira@inbox.test')]),[])
        self.assertEqual(graph([('organization','Solara'),('login','solara/support.4821')]),[])
        self.assertEqual(graph([('organization','Gmail'),('email','mira@gmail.com')]),[])
        self.assertEqual(graph([('identifier','EMP-101'),('login','solara/mira.101')]),[])

    def test_login_needs_a_field_label_and_two_parts(self):
        label=(10,10,110,30,"Workspace login",.98)
        row=(10,42,220,74,"north/mila.1234",.96)
        self.assertEqual(contextual([row]),{})
        self.assertEqual(contextual([label,row]),{1:"login"})
        self.assertEqual(contextual([label,(*row[:4],"north",.95)]),{})

    def test_labeled_version_and_address(self):
        for s in ("Build 1.20.4.32","Release 2.11.4.9","version: v2.3.4.5","Bui1d1.20.3.49"):
            self.assertIsNone(engine._match(s,[]))
        for s in ("192.0.2.21","Server 192.0.2.21","Release from 192.0.2.21"):
            self.assertEqual(engine._match(s,[])[0],"ip")


class Audit(unittest.TestCase):
    def test_schedule_sees_a_short_change_during_scroll(self):
        n,events,repeated=residual._candidates(TRIAL/"first.mp4",quiet)
        self.assertEqual(n,40)
        self.assertEqual(events[0].at,0)
        self.assertEqual(events[-1].at,39)
        self.assertTrue(any(e.at==16 and e.box[0]<=900<=e.box[2] and
                            e.box[1]<=190<=e.box[3] for e in events))
        self.assertGreater(repeated,0)

    def test_unseen_regions_are_reported(self):
        with patch.object(engine,"_read",return_value=[]):
            report=residual.inspect(TRIAL/"first.mp4",budget=2)
        self.assertEqual(report['reads']+report['reused'],2)
        self.assertGreater(report['skipped'],0)
        self.assertEqual(report['candidates'],2+report['skipped'])

    def test_a_moving_patch_with_one_new_mark_is_not_a_repeat(self):
        rng=np.random.default_rng(9)
        prev=rng.integers(30,210,(220,360),dtype=np.uint8)
        cur=np.roll(prev,-6,axis=0)
        box=(80,75,280,170)
        self.assertTrue(residual._translation(prev,cur,box))
        cur[110:125,130:138]=255
        self.assertFalse(residual._translation(prev,cur,box))

    def test_deconflict_and_trace_time_both_directions(self):
        p=TRIAL/"first.mp4"
        rect=(818,171,1041,218)
        with engine._video(p) as cap:
            for _ in range(21):
                ok,img=cap.read()
        self.assertTrue(ok)
        core=residual._bounds(residual.cv2.cvtColor(img,residual.cv2.COLOR_BGR2GRAY),rect)
        hit=dict(group='q',kind='email',box=rect,score=.9,core=core,at=20,start=20,end=21,reason='change')
        residual._extend(p,40,[hit],quiet)
        self.assertEqual((hit['start'],hit['end']),(16,22))
        merged=residual._merge([hit,dict(hit,at=19)])
        self.assertEqual(len(merged),1)
        self.assertNotIn('core',json.dumps(merged))

    def test_repair_tracks_letters_beyond_the_initial_crop(self):
        rng=np.random.default_rng(71)
        gray=np.full((720,1280),210,np.uint8)
        gray[304:334,115:255]=rng.integers(10,120,(30,140),dtype=np.uint8)
        box=105,296,265,342
        core=residual._bounds(gray,box)
        next_frame=np.roll(gray,-23,axis=0)
        new=residual._follow(next_frame,box,core)
        self.assertEqual(new,(105,273,265,319))
        self.assertIsNone(residual._follow(np.full_like(gray,210),new,core))

    def test_one_frame_and_paired_control_are_genuine_recordings(self):
        for name,n in (('scroll-4-1',1),('scroll-4-6',6),('still-4-6',0)):
            folder=TRIAL.parent/name
            data=json.loads((folder/'result.json').read_bytes())
            before=data['before']
            self.assertEqual(len(before['score']['exposed']['invitation']),n)
            self.assertFalse(before['failedFrames'])
            self.assertEqual(before['maskedFrames'],37)
            self.assertFalse((data['after'] or before)['score']['leaked'])
            self.assertNotIn('@',json.dumps(data))

    def test_nearly_black_background_does_not_force_empty_label(self):
        gray=np.full((180,320),64,np.uint8)
        self.assertEqual(list(residual._faint_changes(gray,gray,np.repeat(gray,4,axis=0))),[])
