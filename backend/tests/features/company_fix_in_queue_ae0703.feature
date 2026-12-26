Feature: The automatic fix of a company's carousel runs in the generation queue

  Scenario: The fix waits its turn instead of holding the request
    Given a company's carousel at the content step with a slide under the voice floor
    When the editor asks for the automatic fix
    Then the answer comes at once and says the fix is queued
    And the carousel shows as running until the worker is done

  Scenario: The fix is asked for twice
    Given a company's carousel whose fix is queued
    When the editor asks for the automatic fix again
    Then the editor learns that a run is in progress and nothing more is queued

  Scenario: No check holds the company's carousel
    Given a company's carousel at the content step whose slides all pass
    When the editor asks for the automatic fix
    Then nothing is queued and the answer says there was nothing to fix

  Scenario: The fix itself breaks
    Given a company's carousel whose fix is queued
    When the models or the database fail during the fix
    Then the slides keep their text and the content review is open again

  Scenario: Another run took the carousel over
    Given a company's fix whose run was declared dead and replaced
    When it tries to go on
    Then it stops and changes nothing

  Scenario: The page follows a queued fix
    Given the content step of a company's carousel
    When the automatic fix answers that it is queued
    Then the page reads the workflow again and says the fix is on its way
