Feature: What the security audit of 2026-12-24 closed

  Scenario: A third party's action cannot change under the deploy
    Given the workflows of the repository
    When a step uses an action that GitHub does not publish
    Then it names one exact commit

  Scenario: No password in a database address
    Given the files of the repository
    When a file outside the examples names a database address
    Then its password is a known placeholder

  Scenario: No origin is configured
    Given an installation without a list of allowed origins
    When another site asks to read with the visitor's cookies
    Then the answer does not allow it

  Scenario: An origin is configured
    Given an installation that allows one origin
    When that origin asks to read with the visitor's cookies
    Then the answer allows it, and only for that origin
