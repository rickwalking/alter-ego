Feature: A company draws a carousel with a design family

  A company picks one of the design families for one carousel. The composition is the
  family's; the colours, the logo, the name and the notices are the company's.

  Scenario: A company picks a family for one carousel
    When a person of a company creates a carousel with a family
    Then the carousel keeps that family and is drawn with it

  Scenario: A company without a choice keeps its own design
    When a person of a company creates a carousel without naming a design
    Then the page is the one its usual design draws, byte for byte

  Scenario: A name nobody offers
    When a company asks for a design that does not exist
    Then it is refused and nothing is stored

  Scenario: The company's colours
    Given a company with light, dark, saturated or grey colours
    When a family draws its carousel
    Then every colour of the page comes from the company's
    And every text can be read over what lies behind it

  Scenario: The personal studio keeps the family's own colours
    When a family draws a carousel of the personal studio
    Then the page has the colours of the family

  Scenario: Nothing of the owner on a company's slides
    When a family draws a company's carousel in Portuguese and in English
    Then no slide shows the owner's name, account, site or photo
    And the last slide shows the name, the account and the logo of the company

  Scenario: The logo is shown whole
    Given a company that speaks as a company
    Then its logo is neither cut nor cropped
    But the photo of a person who signs is cut to the shape of the family

  Scenario: A company without a logo and with a long name
    Given a company without a logo whose name has sixty letters
    Then the last slide shows the whole name and leaves no empty place

  Scenario: The notice a company must show
    Given a company whose usual design closes with a notice
    Then every family shows it at the foot of the last slide, in both languages
    And a longer notice takes more lines and stays off the other texts

  Scenario: The source of a claim
    Given a slide of a company that names its source
    Then the family shows it at the foot, and nobody rewrites it in the editor

  Scenario: No photo of the owner on the cover
    Given a company's carousel in a mode that starts with a photo of its author
    Then the family draws the cover without one

  Scenario: Any profile will do
    Given a company the code has never heard of
    Then the families draw it from the profile stored with the carousel

  Scenario: The editor of a company's carousel
    Given a company's carousel with a family
    When it is opened in the editor
    Then the colours to choose from are the ones on its slides
    And its site can be signed, because the family shows it
    And a slide can get a background, a shade and a label

  Scenario: What is judged is what is drawn
    Given a company's carousel with a family
    Then the final review reads the texts the family draws
    And no label or object of the usual design

  Scenario: The plan asks for no objects
    Given a company's carousel with a family
    Then the prompt for its plan offers no objects, which nobody would draw

  Scenario: Approval and files
    Given a company's carousel of eight slides with a family
    When a person approves every slide
    Then each language gets its files

  Scenario: The autopilot with a family
    Given a company's carousel with a family that waits for the approval of its pictures
    Then the autopilot sees no change of a person that is not there
    And it waits when a person did change a slide in the editor

  Scenario: A text a person adds
    Given a carousel with a family
    When a person adds a text to a slide
    Then it is drawn in the reading font of the family
    And a carousel without an added text stays as it is

  Scenario: A company made in the studio
    Given a company that was set up in the studio with two colours and a name
    When a carousel of it is drawn in a design family
    Then every slide has its colours and the last one its name
    And its internal key is on no slide
