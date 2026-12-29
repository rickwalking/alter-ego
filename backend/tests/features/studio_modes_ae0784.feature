Feature: Every studio offers the modes that make sense for it (AE-0784)
  The personal studio teaches, tells a story or shows curiosities, besides the news and
  the point of view. A company also shows curiosities. The chosen mode, persona and style
  reach the texts and the look of the carousel, not only the form.

  Scenario: The personal studio stores each added mode with its choices
    Given the personal studio, a persona, a theme and an image style
    When an educational, a story or a curiosities carousel is created
    Then the carousel keeps the mode, the persona, the theme and the image style
    And it gets the slide contract of its mode

  Scenario: The added modes write with their own prompts
    Given a personal carousel of an added mode and a persona
    When its outline, slides and caption are written
    Then every prompt comes from the pack of that mode
    And the persona's voice is in the prompts that write the slides
    And no prompt compares the topic with software

  Scenario: The chosen mode decides the slides
    Given the contracts of the story and of the curiosities modes
    When they are sized to seven or eight slides
    Then a story runs from the scene to its meaning without a list
    And a curiosities deck has four or five facts and a recap

  Scenario: A curiosity names its source
    Given a curiosities carousel without sources
    When its outline is requested
    Then a clear error is raised and no model is called

  Scenario: A story may come from the brief alone
    Given a story carousel without sources
    When its outline is requested
    Then the outline is written from the brief

  Scenario: A company is not offered a story
    Given a company studio, whose voice is institutional
    When a story carousel is created
    Then it is refused and nothing is stored

  Scenario: A company offers curiosities
    Given a company studio
    When a curiosities carousel is created
    Then it is stored with the company's own look

  Scenario: The modes a studio already had keep their texts
    Given the prompts of the pack a company used before
    When the new pack writes the same educational or news slide
    Then the text is the same

  Scenario: Existing carousels do not change
    Given a personal carousel in news or point of view mode
    When its prompts are chosen
    Then they come from the pack it always had

  Scenario: The slide shows its source
    Given a personal carousel whose slide names a source
    When the slide is drawn in Portuguese and in English
    Then the name of the source is on it, in each layout
    And a slide without a source is drawn as before

  Scenario: The source is edited like the other texts
    Given a finished personal carousel in the editor
    When a person writes the name of a source another way
    Then the slide shows the new name and still names the same source
    And an empty or a too long name is held and never stored

  Scenario: A company's checked source stays as it was checked
    Given a company's carousel in the editor
    When its slides are opened
    Then the source is not offered as a text

  Scenario: The mode decides the structure and the persona the voice
    Given a persona who likes pairs of myth and fact
    When a slide of an added mode is rewritten or scored
    Then the guide keeps the order and the facts and refuses that habit
    And the rewriter is told the title and the facts of the slide

  Scenario: The personas of the older modes keep their guide
    Given a news or point of view carousel
    When its text is rewritten in the persona's voice
    Then the guide and the request are the ones it always had

  Scenario: The outline can weigh its sources
    Given two sources that disagree about a date
    When the outline of an added mode is requested
    Then each source says where it was read
    And the prompt asks for the more reliable one, never for both
    And an older mode gets its sources as before
