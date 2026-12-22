import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from live_feed import Feed, Publisher, git


def position(minute, *sections):
    items = ''.join(f'<itemList><vehId>{i}</vehId><sectOrd>{s}</sectOrd>'
                    '<dataTm>20261217090000</dataTm><plainNo>PRIVATE</plainNo></itemList>'
                    for i,s in enumerate(sections,1))
    return dict(collected_at_kst=f'2026-12-17T09:{minute:02d}:00+09:00',http_status=200,
                api_kind='nowon03_position',body='<ServiceResult><msgHeader><headerCd>0</headerCd></msgHeader>'
                f'<msgBody>{items}</msgBody></ServiceResult>')


class Live(TestCase):
    def test_recent_and_return(self):
        f = Feed()
        f.ingest(position(0,29,41))
        f.ingest(position(1,29))
        s = f.snapshot()
        self.assertEqual(s['disappeared'],[s['positionAt']-60])
        self.assertEqual(s['buses'][0]['since'],s['positionAt']-60)
        self.assertNotIn('PRIVATE',json.dumps(s))
        self.assertNotIn('vehId',json.dumps(s))
        f.ingest(position(2,29,1))
        self.assertFalse(f.snapshot()['disappeared'])

    def test_gap_and_error(self):
        f=Feed()
        f.ingest(position(0,29,41))
        t=f.p_at
        f.ingest(dict(position(1,29),error='timeout'))
        f.ingest(position(1))
        self.assertEqual(f.p_at,t)
        f.ingest(position(2,29))
        self.assertFalse(f.snapshot()['disappeared'])
        self.assertEqual(f.snapshot()['buses'][0]['since'],f.p_at)

    def test_arrivals(self):
        f=Feed()
        f.ingest(position(0,29))
        rec=position(0)
        rec.update(api_kind='nowon03_arrival')
        row='<itemList><stId>110900138</stId><staOrd>29</staOrd><vehId1>1</vehId1><traTime1>4</traTime1><arrmsg1>회차대기</arrmsg1><vehId2>2</vehId2><arrmsg2>8분후[3번째 전]</arrmsg2><traTime2>480</traTime2></itemList>'
        rec['body']=rec['body'].replace('<msgBody>', '<msgBody>'+row.replace('>29<','>13<')+row)
        f.ingest(rec)
        self.assertEqual(f.snapshot()['arrivals'],[dict(seconds=480,atStop=False)])

    def test_independent_branch_and_restart(self):
        initial=os.getcwd()
        with TemporaryDirectory() as tmp:
            try:
                os.chdir(tmp)
                git('init','--bare','feed.git')
                git('init','work')
                os.chdir('work')
                git('remote','add','origin',str(Path(tmp)/'feed.git'))
                Path('untouched').write_text('local')
                git('add','untouched')
                before=git('write-tree')
                pub=Publisher()
                pub.publish([position(0,2)])
                pub.publish([position(1,3)])
                Publisher().publish([position(2,4)])
                self.assertEqual(before,git('write-tree'))
                self.assertEqual(git('ls-tree','--name-only','refs/remotes/origin/nowon03-live'),'latest.json')
                self.assertEqual(json.loads(git('show','refs/remotes/origin/nowon03-live:latest.json'))['buses'][0]['ord'],4)
            finally:
                os.chdir(initial)
