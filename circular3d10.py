"""Independent circular Coulomb cone reference, using direct point forces."""

from itertools import product
import math

import cvxpy as cp
import numpy as np

from robust3d10 import contacts


class CircularCapacity:
    def __init__(self, boxes, mu):
        centers = np.asarray(boxes).mean(axis=1)
        self.n = len(boxes)
        self.mu = mu
        columns = []
        for upper,lower,lo,hi in contacts(boxes):
            for x,y in product((lo[0],hi[0]),(lo[1],hi[1])):
                point = np.array([x,y,boxes[upper][0][2]])
                block = np.zeros((self.n,6,3))
                for i,sign in ((upper,1),(lower,-1)):
                    if i < self.n:
                        block[i,:3] = sign*np.eye(3)
                        block[i,3:] = sign*np.cross(point-centers[i],np.eye(3)).T
                columns.append(block.reshape(6*self.n,3))
        self.matrix = np.column_stack(columns)
        self.force = cp.Variable((3*len(columns),))
        f = cp.reshape(self.force,(len(columns),3),order='C')
        self.gravity = cp.Parameter(6*self.n)
        self.direction = cp.Parameter(6*self.n)
        self.t = cp.Variable(nonneg=True)
        cones = [f[:,2]>=0,cp.norm(f[:,:2],axis=1)<=mu*f[:,2]]
        self.rest_problem = cp.Problem(cp.Minimize(0),cones+[self.matrix@self.force==self.gravity])
        self.peak_problem = cp.Problem(cp.Maximize(self.t),cones+[self.matrix@self.force==self.gravity+self.t*self.direction])

    def _run(self, problem, rhs, peak=False):
        problem.solve(solver='CLARABEL',tol_gap_abs=1e-9,tol_gap_rel=1e-9,tol_feas=1e-9,
                      max_iter=200, warm_start=True)
        if problem.status in (cp.INFEASIBLE,cp.INFEASIBLE_INACCURATE):
            return dict(status=problem.status,value=None)
        if problem.status not in (cp.OPTIMAL,cp.OPTIMAL_INACCURATE):
            raise RuntimeError(f'SOCP status {problem.status}')
        value = float(self.t.value) if peak else 0.0
        expected = rhs+value*self.direction.value if peak else rhs
        forces = self.force.value.reshape(-1,3)
        residual = float(np.max(abs(self.matrix@self.force.value-expected)))
        violation = float(max(0,-np.min(forces[:,2]),np.max(np.linalg.norm(forces[:,:2],axis=1)-self.mu*forces[:,2])))
        if max(residual,violation) > 2e-6:
            raise ArithmeticError(f'SOCP residual {residual}, cone violation {violation}')
        return dict(status=problem.status,value=value,force_residual=residual,cone_violation=violation)

    def rest(self,masses):
        rhs = np.zeros((self.n,6))
        rhs[:,2] = masses
        self.gravity.value = rhs.ravel()
        return self._run(self.rest_problem,self.gravity.value)

    def peak(self,masses,angle):
        rhs = np.zeros((self.n,6))
        rhs[:,2] = masses
        direction = np.array([math.cos(math.radians(angle)),math.sin(math.radians(angle))])
        load = np.zeros_like(rhs)
        load[:,:2] = np.asarray(masses)[:,None]*direction
        self.gravity.value = rhs.ravel()
        self.direction.value = load.ravel()
        return self._run(self.peak_problem,self.gravity.value,peak=True)
