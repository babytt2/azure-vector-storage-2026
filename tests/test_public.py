"""공개본 검사: 선택 규칙, 결정 트리 연결, 금지어."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build  # noqa: E402
import public_guard  # noqa: E402


class PublicTreeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = build.Data()

    def test_select_rule_matches_cell_status(self):
        """요건 하나만 고르면 결과는 그 칸의 판정으로 정해집니다(미지원 탈락, 미확인·추가 확인 보류, 부분 지원·대체 구성 조건부, 지원 통과)."""
        expect = {"not-supported": "eliminated", "unverified": "hold", "needs-confirmation": "hold",
                  "partial": "conditional", "workaround": "conditional", "supported": "pass"}
        for g in self.d.tree["gates"]:
            for rid in g["requirements"]:
                _, rows, _ = build.select_rows(self.d, [rid])
                for row in rows:
                    st = self.d.effective(self.d.req_by_id[rid])[row["service"]]["status"]
                    self.assertEqual(row["result_key"], expect[st], f"{rid}/{row['service']}")

    def test_elimination_wins_over_hold(self):
        """미지원과 미확인이 함께 있으면 탈락이 먼저입니다."""
        for s in self.d.azure:
            ns = [r["id"] for r in self.d.requirements if r["stage"] == "gate" and self.d.effective(r)[s["id"]]["status"] == "not-supported"]
            hold = [r["id"] for r in self.d.requirements if r["stage"] == "gate" and self.d.effective(r)[s["id"]]["status"] in build.HOLD]
            if ns and hold:
                _, rows, _ = build.select_rows(self.d, [ns[0], hold[0]])
                self.assertEqual(next(x for x in rows if x["service"] == s["id"])["result_key"], "eliminated")

    def test_scenarios_reference_known_requirements(self):
        for sc in self.d.tree["scenarios"]:
            for rid in sc["requirements"]:
                self.assertIn(rid, self.d.req_by_id, sc["id"])

    def test_public_guard_clean(self):
        self.assertEqual(public_guard.scan(ROOT), [])


if __name__ == "__main__":
    unittest.main()
