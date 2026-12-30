Feature: A company's slides reach the voice limit before the review (AE-0807)
  A slide under the voice limit holds the review. A company gets the same tries as the
  personal studio, plain titles, and texts that keep their facts and rules.
  The judge, the limit, the number of tries and the correction prompt stay as they are.

  Scenario: A low slide of a company with a file is said again
    Given a new carousel of a company that has a profile file
    And a slide that scores under the voice limit
    When the texts are ready
    Then the slide is said again before the review
    And the new text stays because it scores higher

  Scenario: The tries of a company have a limit
    Given a slide of a company that no try raises
    When the texts are ready
    Then it was tried three times and keeps its text

  Scenario: A try never changes a fact of a company
    Given a slide of a company with a deadline
    When a try gives another number
    Then the slide keeps its text

  Scenario: The try knows the rules of a company
    Given a company with a file and a company made in the studio
    When one of their slides is said again
    Then the prompt asks to keep each condition, exception and deadline
    And it asks for no "eu" and no promise

  Scenario: The plan asks for titles in everyday words
    Given a company with a file and a company made in the studio
    When their slides are planned
    Then the prompt asks for titles a person would say
    And it still asks for every condition and source

  Scenario: A correction makes no statement of its own
    Given a company with a file and a company made in the studio
    When one of their slides is corrected
    Then the prompt asks that an order to the reader stays one
    And that no text states what the slide and its source do not say
    And that no legal or contract term is swapped for another
    And that what one text does not say is never said of another

  Scenario: The correction of a carousel that exists stays as it was
    Given a carousel with the older pack of its company
    When one of its slides is corrected
    Then the prompt is the one of before

  Scenario: A try makes no statement of its own
    Given a company with a file and a company made in the studio
    When one of their slides is said again
    Then the prompt asks that an instruction to check something stays one
    And that the text states nothing the plan and the present text do not say

  Scenario: New carousels of every company use the new texts
    Given the companies with a file and the companies made in the studio
    When a carousel is created
    Then it is stored with the new pack of its kind

  Scenario: Existing carousels do not change
    Given a carousel stored with an older pack
    When its prompts are chosen
    Then they come from that pack

  Scenario: The judge reads what it read before
    Given the older and the newer pack of each kind of company
    When a slide is judged
    Then the voice guide and the judge's prompt are the same

  Scenario: A corrected slide keeps its facts
    Given a slide of a company held only by its voice
    When a correction loses a name or a number, or adds one
    Then the correction is not kept and counts as a try
    And the next one is told what was lost or added

  Scenario: Planned points with a title and a text are kept
    Given a plan whose points have a title and a text each
    When the plan is stored
    Then each point keeps both

  Scenario: A deadline of one year is found in the law
    Given a law that says "1 (um) ano"
    When a slide says one year, in Portuguese or in English
    Then the figure has its source
    And a deadline the law does not have is still refused

  Scenario: A ban that became a check is refused
    Given a slide of a company that says something cannot be agreed
    When a try or a correction only tells the reader to check it
    Then the new text is not kept and the attempt counts
    And the next one is told which words were lost, with their sentence

  Scenario: A softened or hardened rule is refused in both languages
    Given a text with a ban, a negation, a hedge, a condition, an exception or an obligation
    When the new text loses it, or says always, guarantees or never where it did not
    Then the change is found

  Scenario: The same rule in other plain words is accepted
    Given a text with a ban, a negation, a hedge, a condition, an exception or an obligation
    When the new text says the same rule in other words
    Then no change is found

  Scenario: Shortening a correction cannot drop a rule
    Given a correction that keeps every rule but is too long
    When the text that fits lost one of them
    Then the correction is not kept

  Scenario: The English text of a correction keeps its rules too
    Given a slide of a company held only by its voice
    When a correction softens only the English text
    Then the correction is not kept

  Scenario: Older packs do not compare rules
    Given a carousel stored with an older pack or the personal one
    When a slide is said again
    Then its rule words are not compared
