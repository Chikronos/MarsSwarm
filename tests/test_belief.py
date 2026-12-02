import pytest
from decision.belief import update, entropy, BeliefMap


def test_bayesian_example():
    posterior=update((.7,.2,.1),'hielo',.8)
    assert posterior[1]==pytest.approx(2/3)
    assert sum(posterior)==pytest.approx(1)


def test_multiple_scans_and_storm():
    prior=(.9,.05,.05)
    normal=update(prior,'hielo',.8)
    storm=update(prior,'hielo',.6)
    assert normal[1]>storm[1]>prior[1]
    for _ in range(3): prior=update(prior,'hielo',.8)
    assert prior[1]>.85


def test_deduplication_and_depletion():
    b=BeliefMap(); p=(1,2)
    assert b.observe(p,'hielo',.8,('R-1',1))
    old=b.at(p)
    assert not b.observe(p,'hielo',.8,('R-1',1))
    assert b.at(p)==old
    b.mark_empty(p)
    assert not b.observe(p,'hielo',.8,('R-2',2))
    assert b.at(p)==(1.,0.,0.)


def test_entropy_and_degenerate_observation():
    assert entropy((1,0,0))==0
    assert entropy((.5,.5,0))==pytest.approx(1)
    assert update((1.,0.,0.),'hielo',1)==(1.,0.,0.)
