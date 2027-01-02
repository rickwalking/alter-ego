Feature: A company keeps quality rubrics of its own

  Every company is scored by the rubric of the studio. Its people can add rubrics of their
  own and choose one for a new carousel. A rubric belongs to the company that made it,
  whatever its name says. It never touches the locked rules about claims and sources.

  Scenario: A rubric is made, read, changed and removed
    Given a person of a company
    When they add a rubric, change it and remove it
    Then each time the list shows what they did, after the rubric of the studio

  Scenario: Who may change the rubrics
    When somebody without a session, or an editor of the owner who chose the company, asks for them
    Then they are refused, for only its own people and an administrator who works there may

  Scenario: The administrator works in the company
    Given the administrator chose the company
    When they add a rubric
    Then the people of the company see it, and the personal studio does not

  Scenario: The rubric of another company
    Given a company has a rubric
    When a person of another company changes it, removes it or creates a carousel with it
    Then each answer is the one for a rubric that does not exist

  Scenario: The rubric of the owner
    Given the personal studio has a rubric
    When a person of a company changes it, removes it or creates a carousel with it
    Then each answer is the one for a rubric that does not exist

  Scenario: The personal studio and the rubric of a company
    Given a company has a rubric
    When the owner lists, reads, changes, removes, tries or uses rubrics
    Then the one of the company is never there

  Scenario: A name claims nothing
    Given a company names its rubric like the one of the owner, or like the one another company starts with
    When each studio creates a carousel without a choice
    Then each one gets its own rubric, and nobody sees the one of somebody else

  Scenario: The owner cannot take the name a company starts with
    When the owner names a rubric like the one of a company
    Then it is refused with a code

  Scenario: The rubric of the studio stays as it is
    When a person of a company changes or removes the rubric of the studio
    Then the answer is the one for a rubric that does not exist

  Scenario: The choice of a new carousel
    When a person of a company creates a carousel with a rubric of the company
    Then the carousel is scored by it
    And without a choice it is scored by the rubric of the studio, as before

  Scenario: A rubric is changed while carousels use it
    Given a carousel was created with a rubric
    When the rubric is changed
    Then that carousel keeps the criteria it was created with
    And a new carousel gets the changed ones

  Scenario: A rubric is removed while carousels use it
    Given a carousel was created with a rubric
    When the rubric is removed
    Then that carousel keeps its criteria
    And no new carousel can be created with the rubric

  Scenario: Limits
    When a rubric has no criterion, too many of them or a text that is too long, or the company has all the rubrics it may have
    Then it is refused and nothing is stored

  Scenario: The text of a rubric is data
    Given a rubric that gives orders to the model in its name and its criteria
    When the prompts of the writer and of the judge are made
    Then the orders are not in them, and no line of the rubric starts a part of the prompt

  Scenario: The easiest rubric does not open the locked rules
    Given a rubric whose only criterion asks for a score of 0
    When a carousel of an insurance company breaks a rule about claims
    Then the final approval is refused, as with any rubric

  Scenario: The voice still has to reach 70
    Given a rubric whose only criterion asks for a score of 0
    When the texts score less than 70 for the voice
    Then the approval is still refused

  Scenario: Somebody removes a rubric while a carousel is created with it
    Given a carousel is being created with a rubric
    When somebody removes the rubric before the carousel is stored
    Then the carousel is stored with its criteria, and the rubric is not offered any more
