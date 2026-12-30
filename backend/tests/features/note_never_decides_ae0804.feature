Feature: A note on a carousel never decides its review
  A person who sends a carousel back and says what to change gets that step done again.
  Saving the note must leave the carousel where it is, whatever was approved before.

  Scenario: A new outline asked for after a send-back is planned with the note
    Given a carousel at its final review
    And it was sent back to the outline
    When the person asks for changes with a note
    Then the outline is changed with that note
    And its review waits for the person

  Scenario: An outline approved as it is goes on without a new plan
    Given a carousel sent back from its final review to the outline
    When the person approves the outline
    Then no new outline is planned
    And the carousel waits at the texts

  Scenario: Only the texts of a changed plan are written again
    Given a finished carousel whose outline was changed at one slide after a send-back
    When the person approves the outline
    Then the text of that slide is written again
    And the other texts stay as they were

  Scenario: Two rounds of changes are both written
    Given a finished carousel sent back to its outline
    And its outline was changed at one slide and then at another
    When the person approves the outline
    Then the texts of both slides are written again

  Scenario: A whole new outline gets whole new texts
    Given a finished carousel sent back to its outline
    When the person refuses the outline without a note and approves the new one
    Then every text is written again

  Scenario Outline: A note leaves a carousel that was sent back at its step
    Given a carousel sent back from its final review to <step>
    When a note is saved
    Then the carousel still waits at <step>
    And asking for changes keeps it at <step>

    Examples:
      | step     |
      | research |
      | outline  |
      | content  |
      | design   |
      | images   |

  Scenario Outline: An approved carousel sent back with a note goes to the step
    Given an approved carousel
    When the person sends it back to <step> with a note
    Then the carousel waits at <step>

    Examples:
      | step     |
      | research |
      | outline  |
      | content  |
      | design   |
      | images   |

  Scenario: A note on an approved carousel keeps it approved
    Given an approved carousel
    When a note is saved
    Then the carousel is still approved and can still be sent back

  Scenario: A second send-back goes where the person asks
    Given a carousel that was sent back to the pictures and is at its final review again
    When the person sends it back to the texts with a note
    Then the carousel waits at the texts
