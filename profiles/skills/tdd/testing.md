Test observable behavior through the public interface.

Prefer real implementations. Substitute external dependencies
when necessary, preserving the behavior the test relies on.

An interaction is worth asserting when it is itself part
of the contract.

A good test survives a correct rewrite and fails when
the required behavior breaks.
