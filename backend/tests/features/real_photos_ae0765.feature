Feature: Photos of real people and places in the slide editor
  A person finds a photo in Wikimedia Commons that may be used, and its author is named
  on the slide.

  Scenario: A photo is found
    When a person searches for a name
    Then only photos that may be changed and used commercially come back
    And none that asks for the same licence on the slide
    And each comes with its author and licence

  Scenario: The author is named on the slide
    When a person puts a found photo on a slide
    Then the slide names the author and the licence, in the language of the slide
    And the carousel keeps its own copy of the photo

  Scenario: A page sends another credit
    Given a slide with a photo of others
    When a page saves the look without the author, or with another one
    Then the slide names the author all the same

  Scenario: The photo is used in another carousel
    Given a carousel with a photo of others
    When another carousel of the same studio takes it
    Then its author goes with it

  Scenario: Another picture takes its place
    Given a slide with a photo of others
    When a person puts a colour or a picture of their own there
    Then no author is named

  Scenario: The rights of the person on the photo
    Given a carousel of a company
    When somebody takes a photo without saying that they know about the rights
    Then it is refused
    And a personal carousel does not ask

  Scenario: The licence changed
    Given a photo that may no longer be used
    When a person takes it
    Then it is refused and nothing is kept

  Scenario: Wikimedia Commons is busy
    When the search is busy
    Then it is asked again
    And after some tries the person is told

  Scenario: What Commons learns
    When a person searches or takes a photo
    Then Commons learns the words and the address of this installation, and nothing of the person
