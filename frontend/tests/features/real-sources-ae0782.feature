Feature: The research says where each finding is from

  Scenario: A finding of a page shows who, when and where
    Given a finding with a publisher, an author, a day and an address
    When the owner opens the research
    Then the three facts are shown before a link to the page

  Scenario: An unknown fact is left out
    Given a finding of a page without author and day
    When the owner opens the research
    Then only the address is shown

  Scenario: Typed text shows no source
    Given a finding of a text the owner typed
    When the owner opens the research
    Then no address is shown
