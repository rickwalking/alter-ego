Feature: An approval counts for the text it was given to
  As the person who approves a company's carousels
  I want a later change of the text to ask for my approval again
  So that nothing is published that was neither scored nor approved

  Scenario: A changed text takes the approval back
    Given an approved carousel of a company with quality scores
    When someone changes a text on a finished slide
    Then the carousel waits in its final review again
    And the scores of the old text are gone

  Scenario: The new text is scored by the next approval
    Given a carousel whose approval was taken back
    When the new text scores below its minimum
    Then the next approval is held
    And it is given once the text reaches its minimum

  Scenario: A repaired text is the one its review shows
    Given an approved carousel of a company whose finished text needs a repair
    When it is repaired
    Then the carousel waits in its final review with the repaired text

  Scenario: A change that nobody scores keeps the approval
    Given an approved carousel of a company
    When only a size or the English text changes
    Then it stays approved

  Scenario: Other carousels keep their approval
    Given an approved carousel that is personal or has no quality rubric
    When a text changes
    Then it stays approved

  Scenario: An approval that cannot be taken back keeps the text
    Given an approved carousel that is already public or whose review cannot open again
    When someone changes a text
    Then the change is refused and nothing is stored

  Scenario: Finishing in the editor says that an approval is needed
    Given an approved carousel of a company open in the slide editor
    When it is finished with another text
    Then the new files are made and the answer says that it needs an approval

  Scenario: An approval held by the scores is not a failure
    Given a final approval that the scores hold
    When the run ends
    Then it is not reported as a failed run

  Scenario: A word too long for the slide is not approved
    Given a slide with a new text that does not fit
    When it is approved
    Then the approval is refused and names the slide

  Scenario: Files that a text stops name the slide
    Given approved slides with a text that does not fit
    When finishing fails to make the files
    Then the answer names the slide and the reason
