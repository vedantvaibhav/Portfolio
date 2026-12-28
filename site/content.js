// Everything the site says. Change the words here; nothing else needs touching.
// Each project: slug (its address, #product/first-product), name, year, role, with, line (under its card), cover, and story: [heading, text] pairs. link is optional.
const SAMPLE = [
  ['The problem', 'What was not working, for whom, and why it mattered enough to fix. Two or three sentences are plenty.'],
  ['What I did', 'The one idea the work turned on, and the part of it that was mine. Name the hard decision and what was given up for it.'],
  ['What changed', 'How it went once people had it. A number if there is one, a sentence someone said if there is not.'],
];
const project = (slug, name, cover, line, role) => ({ slug, name, cover, line, role, year: '20XX', with: 'Team or client', story: SAMPLE });

const SITE = {
  name: 'Vedant Vaibhav',
  line: 'I design products, make them move, and build them.',
  sample: 'Projects, dates and pictures are samples for now.',              // set to '' once the real ones are in
  links: [{ name: 'GitHub', url: 'https://github.com/vedantvaibhav' }],      // add email, LinkedIn, X here
  work: {
    product: [
      project('first-product', 'First product', 0, 'One line on what it was and what I did.', 'Product design'),
      project('second-product', 'Second product', 1, 'One line on what it was and what I did.', 'Product design'),
      project('third-product', 'Third product', 2, 'One line on what it was and what I did.', 'Design system'),
    ],
    motion: [
      project('launch-film', 'Launch film', 0, 'One line on what it was and what I did.', 'Direction and animation'),
      project('interface-motion', 'Interface motion', 1, 'One line on what it was and what I did.', 'Motion design'),
      project('loops', 'Loops', 2, 'One line on what it was and what I did.', 'Animation'),
    ],
    code: [
      project('web-build', 'Web build', 0, 'One line on what it was and what I did.', 'Design and front end'),
      project('tool', 'Tool', 1, 'One line on what it was and what I did.', 'Design and build'),
      project('experiment', 'Experiment', 2, 'One line on what it was and what I did.', 'Play'),
    ],
  },
  me: {
    about: ['A few lines about who I am, how I got here and what I like working on. This one is a sample too.'],
    face: 'What is on my face',
    // turn: how far his head goes to show it, in degrees. Positive shows his left side.
    stickers: [
      { name: 'Sloosh', turn: -14 },
      { name: 'shopOS', turn: 52 },
      { name: 'Mysa', turn: 44 },
      { name: 'Christ University', turn: 66 },
      { name: 'Bug, my dog', turn: -58 },
      { name: 'Whatever is playing', turn: -24 },
    ],
    jobs: [['20XX to now', 'Where I am now', 'Role'], ['20XX to 20XX', 'Where I was before', 'Role'], ['20XX to 20XX', 'Where it started', 'Role']],
    hello: 'Say hello',
  },
};
