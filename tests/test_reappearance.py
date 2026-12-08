import copy
import unittest
from collector import body_fields
from check_reappearance import inspect


def row(kind, stamp, content):
    return dict(record_type='response', api_kind=kind, collected_at_kst=f'2026-12-09T09:{stamp}+09:00',
                http_status=200, error=None, **body_fields(('<ServiceResult><msgHeader><headerCd>0</headerCd></msgHeader><msgBody>' + content + '</msgBody></ServiceResult>').encode()))


class ReappearanceTests(unittest.TestCase):
    def test_match_is_observation_not_actual_waiting_time(self):
        arrival = row('nowon03_arrival','00:00','<itemList><staOrd>42</staOrd><arsId>11283</arsId><vehId1>123</vehId1><traTime1>60</traTime1></itemList>')
        before = row('nowon03_position','00:00','<itemList><vehId>123</vehId><sectOrd>41</sectOrd></itemList>')
        after = row('nowon03_position','01:30','<itemList><vehId>123</vehId><sectOrd>1</sectOrd></itemList>')
        rows = [after, before, arrival]
        original = copy.deepcopy(rows)
        report = inspect(rows)
        self.assertEqual(rows, original)
        self.assertEqual(len(report['matches']), 1)
        result = report['matches'][0]
        self.assertEqual(result['seconds_since_terminal_observation'], 90)
        self.assertEqual(result['seconds_since_predicted_arrival'], 30)
        self.assertEqual(result['previous_position']['section'], '41')

    def test_first_stop_and_zero_vehicle_are_not_terminal_candidates(self):
        rows = [row('nowon03_arrival','00:00','<itemList><staOrd>1</staOrd><arsId>11283</arsId><vehId1>123</vehId1></itemList><itemList><staOrd>42</staOrd><arsId>11283</arsId><vehId1>0</vehId1></itemList>'),
                row('nowon03_position','00:30','<itemList><vehId>123</vehId><sectOrd>2</sectOrd></itemList>')]
        self.assertEqual(inspect(rows)['matches'], [])
        self.assertEqual(inspect(rows)['terminal_vehicle_ids'], [])

    def test_ongoing_origin_sightings_do_not_repeat_matches(self):
        a='<itemList><staOrd>42</staOrd><arsId>11283</arsId><vehId1>123</vehId1></itemList>'
        p='<itemList><vehId>123</vehId><sectOrd>1</sectOrd></itemList>'
        rows=[row('nowon03_arrival','00:00',a),row('nowon03_position','00:30',p),row('nowon03_arrival','01:00',a),row('nowon03_position','01:30',p)]
        self.assertEqual(len(inspect(rows)['matches']),1)
