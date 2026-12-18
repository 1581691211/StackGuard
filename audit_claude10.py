"""Two boundary fixtures for the Claude mass-screening gate."""

import json

from contact3d import capacity
from robust3d10 import worst_capacity


def main():
    methods = ('full','ground','split_ground','unit')

    # The middle and upper boxes' combined center is over their support
    # patch only when the upper mass is at most twice the middle mass.
    boxes = [((0,0,0),(1,1,.5)),((.3,0,.5),(1.3,1,1)),((.9,0,1),(1.3,1,1.4))]
    intervals = [(1,2),(1,2),(1,4)]
    all_low = capacity(boxes,[1,1,1],.75,0)
    assert all_low > 0
    for mode in methods:
        try:
            worst_capacity(boxes,intervals,.75,0,mode=mode)
        except ValueError as error:
            assert str(error) == 'No equilibrium at rest'
            print(json.dumps(dict(case='rest_infeasible_corner', boxes=boxes, intervals=intervals,
                                  angle=0, mode=mode, all_low_capacity=all_low, status='rejected')))
        else:
            raise AssertionError(f'{mode} accepted a rest-infeasible mass corner')

    # The top box's center lies on its support edge. The -x margin is zero.
    boxes = [((0,0,0),(1,1,.5)),((.5,0,.5),(1.5,1,1))]
    intervals = [(1,2),(1,2)]
    for mode in methods:
        value = worst_capacity(boxes,intervals,.75,180,mode=mode)['value']
        assert abs(value)<1e-7
        print(json.dumps(dict(case='zero_margin', boxes=boxes, intervals=intervals,
                              angle=180, mode=mode, value=value)))


if __name__ == '__main__':
    main()
