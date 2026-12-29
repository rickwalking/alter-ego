Feature: A page that introduces the team to a beginner
  As someone who is new to a studio
  I want to know who the agents are and what each one does
  So that I can make my first carousel without asking anyone

  Scenario: The agents are introduced in the order of the work
    Given a studio with its six agents
    When someone opens the page
    Then each agent has a picture, a name, a role and what they do
    And they stand under the steps of the create page, in the same order
    And each step says what the person does there
    And the autopilot comes last

  Scenario: The names are those the studio chose
    Given a made-up company that renamed every agent
    When its page opens
    Then it shows the names of that company and none of the default ones

  Scenario: The page is told in Portuguese and in English
    Given the page in either language
    Then every text is in that language and has no em dash

  Scenario: What happens after the approval depends on the studio
    Given a studio that may publish, and one that only downloads the files
    When each opens the page
    Then the last step says what that studio can do

  Scenario: The names are still loading
    Given a team that takes long to load
    When the page opens
    Then the texts can be read already and the names have a loading sign

  Scenario: The team cannot be read
    Given a team that fails to load
    When the page opens
    Then it says so and offers to try again
    And each agent is introduced by the role

  Scenario: A picture that cannot be loaded
    Given a picture that fails to load
    When the page is open
    Then the first letter of the name stands in its place

  Scenario: The end leads on
    Given a person of the studio
    When they reach the end of the page
    Then they can start a carousel
    And they can rename the agents without leaving, and the page shows the new name

  Scenario: The names open where the person can see them
    Given a person at the end of the page
    When they open the names of the agents
    Then the card comes into view and has the focus
    And it does so without a glide for someone who asked for less motion
    And closing it leaves the focus on the button

  Scenario: The way in from the main page
    Given the main page of a studio
    When someone opens it
    Then one line leads to the page

  Scenario: A studio without a main page
    Given a company whose first page is the create page
    When someone opens it
    Then the same line leads to the page from there

  Scenario: Every studio has the page and its pictures
    Given the personal studio, a company's own site and the studio's address
    Then each one serves the page and the pictures of the agents
