Feature: What the writers may write fits every slide design (AE-0830)
  A company chooses the design of its carousel, and the contract says how long each text
  may be. A slide written within those limits is never refused for its length.

  Scenario: The longest slide of each type fits
    Given every design and every contract new carousels are made with
    And a cover, a text, a summary, a checklist and a closing slide at their limits
    When the slide is drawn in Portuguese and in English, with and without a photo
    Then each design finds room for it, also with four points and a source

  Scenario: A shorter list is not refused for a rounding
    Given the film design and a summary whose texts are far below their limits
    When the free room is shared out between its points
    Then the slide fits

  Scenario: A design without room for its contract is found
    Given a design that cannot draw four long points
    When it is tried with the limits of the contract
    Then the slides it refuses are named

  Scenario: The browser finds every text in its place
    Given a carousel with the longest texts of its contract
    When its files are made in each design
    Then no text is cut, leaves the slide or lies over another

  Scenario: A carousel that had room keeps its composition
    Given a list that a design already had room for
    Then it is drawn in the composition it had
