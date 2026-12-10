"""Synestharium engine: pick a pillar, make a variation, preview it, export it.

Lives on /project1/engine as an extension. Controls (custom parameters, page Engine):
    Pillar          which of the five sketches is live (only that one cooks)
    New Variation   picks a fresh seed; every sketch reads its behaviour from the seed
    Seed            type a seed back in to reproduce a take exactly
    Preview         restarts the clock from 0 and opens the output in a window
    Export          renders Duration seconds, frame-exact, into the inbox (or the test folder)
    Draft Export    the same take at 540 x 960, always into the test folder (about 4x faster)
    Test Export     on: write to td/engine/test_exports instead of the inbox
    Offset Y        the one place the artwork's vertical position is set (px from centre, - is up)

Sketches are pure functions of (time, seed), so a take re-renders identically from its seed.
Exports render to td/engine/_render first and are moved into the inbox only when complete,
so /reel never sees a half-written file. Every export is logged in td/engine/exports.csv.
"""

import csv
import datetime
import os
import random
import re
import shutil

PILLARS = [
    ('beyond_the_self', 'Beyond the Self'),
    ('patterns_of_existence', 'Patterns of Existence'),
    ('digital_soul', 'The Digital Soul'),
    ('human_condition', 'The Human Condition'),
    ('inner_universe', 'The Inner Universe'),
]
# Names already used in the inbox history (synestharium1..3, synestharium_005): continue after.
FIRST_INDEX = 6


class EngineExt:
    def __init__(self, ownerComp):
        self.owner = ownerComp

    # ------------------------------------------------------------------ paths
    @property
    def EngineDir(self):
        return os.path.join(project.folder, 'engine')

    @property
    def InboxDir(self):
        return os.path.normpath(os.path.join(project.folder, '..', 'assets', 'td-inbox'))

    @property
    def TestDir(self):
        return os.path.join(self.EngineDir, 'test_exports')

    @property
    def RenderDir(self):
        return os.path.join(self.EngineDir, '_render')

    # ------------------------------------------------------------------ clock
    def Time(self):
        """Sketch clock in seconds since the last Preview/Export start."""
        start = self.owner.fetch('start_frame', 0, search=False)
        t = (absTime.frame - start) / 60.0
        if not self.owner.fetch('exporting', False, search=False):
            dur = max(self.owner.par.Duration.eval(), 1.0)
            t = t % dur
        return max(t, 0.0)

    def Restart(self):
        self.owner.store('start_frame', absTime.frame)

    # ------------------------------------------------------------------ controls
    def SelectPillar(self, *args):
        idx = self.owner.par.Pillar.menuIndex
        for i, (name, _) in enumerate(PILLARS):
            comp = self.owner.op(name)
            if comp is not None:
                comp.allowCooking = (i == idx)
        self.Status('{}  seed {}'.format(PILLARS[idx][1], self.owner.par.Seed.eval()))

    def NewVariation(self, *args):
        rng = random.Random()
        seed = rng.randint(1, 99999)
        while seed == self.owner.par.Seed.eval():
            seed = rng.randint(1, 99999)
        self.owner.par.Seed = seed
        self.Restart()
        self.Status('{}  seed {}'.format(self.PillarLabel(), seed))

    def Preview(self, *args):
        self.Restart()
        self.owner.op('out').openViewer()

    def PillarName(self):
        return PILLARS[self.owner.par.Pillar.menuIndex][0]

    def PillarLabel(self):
        return PILLARS[self.owner.par.Pillar.menuIndex][1]

    def Status(self, msg):
        self.owner.par.Status = msg
        print('[engine]', msg)

    # ------------------------------------------------------------------ export
    def NextIndex(self):
        """Next inbox number: after everything in the inbox and every real export logged.
        Test exports never use up a number."""
        used = [FIRST_INDEX - 1]
        pat = re.compile(r'synestharium_(\d{3,})', re.I)
        if os.path.isdir(self.InboxDir):
            for f in os.listdir(self.InboxDir):
                m = pat.match(f)
                if m:
                    used.append(int(m.group(1)))
        log = os.path.join(self.EngineDir, 'exports.csv')
        if os.path.isfile(log):
            with open(log) as fh:
                for row in csv.DictReader(fh):
                    if row.get('test') == '1':
                        continue
                    try:
                        used.append(int(row['index']))
                    except (KeyError, ValueError):
                        pass
        return max(used) + 1

    def DraftExport(self, *args):
        self.Export(draft=True)

    def Export(self, *args, test=None, draft=False):
        if self.owner.fetch('exporting', False, search=False):
            self.Status('already exporting')
            return
        if test is None:
            test = bool(self.owner.par.Testexport.eval())
        if draft:
            test = True                     # a draft never goes to the inbox
        dur = float(self.owner.par.Duration.eval())
        seed = int(self.owner.par.Seed.eval())
        idx = self.NextIndex()
        prefix = 'draft_' if draft else ('test_' if test else '')
        name = '{}synestharium_{:03d}_{}_s{}_{}s.mp4'.format(prefix, idx, self.PillarName(),
                                                          seed, int(round(dur)))
        dest_dir = self.TestDir if test else self.InboxDir
        os.makedirs(self.RenderDir, exist_ok=True)
        os.makedirs(dest_dir, exist_ok=True)
        tmp = os.path.join(self.RenderDir, name)
        if os.path.exists(tmp):
            os.remove(tmp)
        frames = int(round(dur * 60))
        rec = self.owner.op('rec')
        rec.par.record = False
        rec.par.file = tmp
        rec.par.limitlength = True          # exactly `frames` frames, however the stop lands
        rec.par.lengthunit = 'frames'
        rec.par.length = frames
        rec.par.outputresolution = 'useinput'
        self.SetDraftSize(draft)            # a draft draws a quarter of the pixels, all the way through
        if draft:
            rec.par.avgbitrate, rec.par.peakbitrate = 8000, 12000
        else:
            rec.par.avgbitrate, rec.par.peakbitrate = 30000, 45000
        self.owner.store('export_job', {
            'tmp': tmp, 'dest': os.path.join(dest_dir, name), 'frames': frames,
            'index': idx, 'seed': seed, 'pillar': self.PillarName(), 'test': test, 'dur': dur,
            'realtime': project.realTime, 'draft': draft,
        })
        # frame-exact: no dropped frames while recording
        project.realTime = False
        self.owner.store('exporting', True)
        self.owner.store('start_frame', absTime.frame + 1)
        self.owner.store('export_started', absTime.frame + 1)
        rec.par.record = True
        self.Status('exporting {} ({} frames)'.format(name, frames))
        run('op({!r}).ext.EngineExt._exportTick()'.format(self.owner.path), delayFrames=1)

    def SetDraftSize(self, draft):
        """Half-size sketches (540) and output (540 x 960) for a draft; full size otherwise."""
        k = 2 if draft else 1
        for name, _ in PILLARS:
            comp = self.owner.op(name)
            if comp is not None:
                comp.op('art').par.resolutionw = 1080 // k
                comp.op('art').par.resolutionh = 1080 // k
        frame = self.owner.op('frame')
        frame.par.resolutionw, frame.par.resolutionh = 1080 // k, 1920 // k

    def _exportTick(self):
        job = self.owner.fetch('export_job', None, search=False)
        if job is None:
            return
        done = absTime.frame - self.owner.fetch('export_started', 0, search=False)
        if done < job['frames'] + 2:
            if done % 300 == 0:
                self.Status('exporting {}: {:.0f}%'.format(os.path.basename(job['dest']),
                                                          100.0 * done / job['frames']))
            run('op({!r}).ext.EngineExt._exportTick()'.format(self.owner.path), delayFrames=1)
            return
        rec = self.owner.op('rec')
        rec.par.record = False
        self.owner.store('exporting', False)
        self.SetDraftSize(False)
        project.realTime = job['realtime']
        # the movie file closes on the next frame: move it then
        run('op({!r}).ext.EngineExt._exportFinish()'.format(self.owner.path), delayFrames=10)

    def _exportFinish(self):
        job = self.owner.fetch('export_job', None, search=False)
        self.owner.unstore('export_job')
        if job is None or not os.path.isfile(job['tmp']):
            self.Status('export failed: no file written')
            return
        dest = job['dest']
        base, ext = os.path.splitext(dest)
        n = 2
        while os.path.exists(dest):                  # never overwrite an earlier take
            dest = '{}_{}{}'.format(base, n, ext)
            n += 1
        job['dest'] = dest
        shutil.move(job['tmp'], dest)
        log = os.path.join(self.EngineDir, 'exports.csv')
        new = not os.path.isfile(log)
        with open(log, 'a', newline='') as fh:
            w = csv.writer(fh)
            if new:
                w.writerow(['index', 'date', 'pillar', 'seed', 'seconds', 'test', 'file'])
            w.writerow([job['index'], datetime.datetime.now().isoformat(timespec='seconds'),
                        job['pillar'], job['seed'], job['dur'], int(job['test']),
                        os.path.basename(job['dest'])])
        kind = ' (draft)' if job.get('draft') else (' (test)' if job['test'] else ' (inbox)')
        self.Status('exported {}{}'.format(os.path.basename(job['dest']), kind))
