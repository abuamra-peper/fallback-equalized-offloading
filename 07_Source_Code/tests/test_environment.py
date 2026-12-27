import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from check_environment import problems
GOOD = dict(missing_tools=[], root=True, cores=4, netemu=True, tcp_congestion_control="bbr")


def test_same_machine_passes(): assert problems(GOOD) == []
def test_cubic_is_refused(): assert "cubic" in problems(dict(GOOD, tcp_congestion_control="cubic"))[0]
def test_other_problems_are_named(): assert len(problems(dict(GOOD, missing_tools=["chrt"], root=False, cores=2, netemu=False))) == 4
