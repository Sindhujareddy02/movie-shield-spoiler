import re
import json
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# Core ML libraries
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import RandomForestClassifier, VotingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.preprocessing import StandardScaler

# NLP libraries
import nltk
from nltk.sentiment import SentimentIntensityAnalyzer
from nltk.tokenize import sent_tokenize, word_tokenize
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from nltk.chunk import ne_chunk
from nltk.tag import pos_tag

# Download required NLTK data
def download_nltk_data():
    """Download all required NLTK data"""
    required_data = [
        'punkt', 'punkt_tab', 'stopwords', 'wordnet', 'vader_lexicon',
        'averaged_perceptron_tagger', 'maxent_ne_chunker', 'words', 'omw-1.4'
    ]
    
    for data in required_data:
        try:
            nltk.data.find(f'tokenizers/{data}')
        except LookupError:
            try:
                nltk.data.find(f'corpora/{data}')
            except LookupError:
                try:
                    nltk.data.find(f'taggers/{data}')
                except LookupError:
                    try:
                        nltk.data.find(f'chunkers/{data}')
                    except LookupError:
                        try:
                            nltk.data.find(f'sentiment/{data}')
                        except LookupError:
                            print(f"Downloading {data}...")
                            nltk.download(data, quiet=True)

# Download NLTK data
download_nltk_data()

@dataclass
class SpoilerResult:
    """Result class for spoiler detection"""
    is_spoiler: bool
    confidence: float
    spoiler_type: str
    severity_score: float
    detected_entities: List[str]
    emotional_intensity: float
    temporal_position: Optional[str]
    explanation: str

class MovieShieldDetector:
    """Advanced Movie Spoiler Detection System with Multiple Unique Approaches"""
    
    def __init__(self):
        self.sia = SentimentIntensityAnalyzer()
        self.lemmatizer = WordNetLemmatizer()
        self.stop_words = set(stopwords.words('english'))
        
        # Spoiler pattern dictionaries
        self.spoiler_patterns = {
            'death_patterns': [
                r'\b(dies?|killed?|dead|death|murdered?|suicide)\b',
                r'\b(rip|rest in peace|goodbye)\b',
                r'\b(funeral|grave|coffin|burial)\b'
            ],
            'ending_patterns': [
                r'\b(ending|finale?|conclusion|final scene)\b',
                r'\b(credits?|epilogue|last episode)\b',
                r'\b(series finale|season finale)\b'
            ],
            'twist_patterns': [
                r'\b(plot twist|twist|shocking|unexpected)\b',
                r'\b(reveal|revelation|truth|secret)\b',
                r'\b(surprise|stunned|mind.blown)\b'
            ],
            'relationship_patterns': [
                r'\b(marry|married|wedding|divorce)\b',
                r'\b(dating|relationship|couple|breakup)\b',
                r'\b(kiss|romance|love interest)\b'
            ],
            'context_patterns': [
                r'\bi can\'t believe\b',
                r'\bwhen .*? (dies?|reveals?|turns out)\b',
                r'\bthe part where\b',
                r'\bif you haven\'t seen\b',
                r'\bspoiler alert\b',
                r'\bdon\'t read if\b'
            ]
        }
        
        # Character archetypes and common names
        self.character_indicators = [
            'protagonist', 'antagonist', 'villain', 'hero', 'heroine',
            'main character', 'lead', 'star', 'bad guy', 'good guy'
        ]
        
        # Temporal indicators
        self.temporal_indicators = {
            'early': ['beginning', 'start', 'first act', 'opening', 'intro'],
            'middle': ['middle', 'second act', 'halfway', 'mid-season'],
            'late': ['end', 'ending', 'final act', 'climax', 'finale', 'conclusion']
        }
        
        # Initialize models
        self.vectorizer = TfidfVectorizer(max_features=5000, stop_words='english', ngram_range=(1, 3))
        self.scaler = StandardScaler()
        self.ensemble_model = None
        self.is_trained = False
        
    def create_sample_data(self) -> Tuple[List[str], List[int]]:
        """Create sample training data for demonstration"""
        spoiler_texts = [
            "I can't believe Tony Stark dies in the end",
            "The twist when it's revealed that he's been dead all along",
            "She kills the main villain in the final battle",
            "They get married in the season finale",
            "The ending where everyone dies was so shocking",
            "When the hero sacrifices himself to save everyone",
            "The plot twist about her being the killer",
            "I cried when the dog died",
            "The revelation that they're siblings",
            "The final scene shows him alive again",
            "Spoiler alert: the butler did it",
            "Don't read if you haven't seen it - he betrays them",
            "The part where she reveals she's pregnant",
            "The shocking death in episode 5",
            "When they finally kiss in the rain scene"
        ]
        
        non_spoiler_texts = [
            "This movie is really good, you should watch it",
            "Great acting and cinematography",
            "The soundtrack is amazing",
            "I loved the character development",
            "The special effects were incredible",
            "Highly recommend this to everyone",
            "Going to watch this tonight",
            "The trailer looks interesting",
            "Has anyone seen this movie?",
            "What's everyone's favorite scene?",
            "The director did a great job",
            "Planning to binge watch this series",
            "The reviews are really positive",
            "Looking forward to the sequel",
            "The cast is perfect for their roles"
        ]
        
        texts = spoiler_texts + non_spoiler_texts
        labels = [1] * len(spoiler_texts) + [0] * len(non_spoiler_texts)
        
        return texts, labels
    
    def extract_features(self, text: str) -> Dict:
        """Extract comprehensive features from text"""
        features = {}
        text_lower = text.lower()
        
        # Basic text features
        features['text_length'] = len(text)
        features['word_count'] = len(text.split())
        
        # Safe sentence tokenization with fallback
        try:
            features['sentence_count'] = len(sent_tokenize(text))
        except:
            # Fallback: count sentences by period, exclamation, question marks
            features['sentence_count'] = len([s for s in re.split(r'[.!?]+', text) if s.strip()])
        
        # Pattern matching features
        for pattern_type, patterns in self.spoiler_patterns.items():
            count = sum(len(re.findall(pattern, text_lower, re.IGNORECASE)) for pattern in patterns)
            features[f'{pattern_type}_count'] = count
            features[f'has_{pattern_type}'] = int(count > 0)
        
        # Sentiment features
        sentiment_scores = self.sia.polarity_scores(text)
        features.update({
            'sentiment_compound': sentiment_scores['compound'],
            'sentiment_positive': sentiment_scores['pos'],
            'sentiment_negative': sentiment_scores['neg'],
            'sentiment_neutral': sentiment_scores['neu']
        })
        
        # Emotional intensity (high emotion often indicates spoilers)
        features['emotional_intensity'] = abs(sentiment_scores['compound'])
        
        # Character mention features
        char_mentions = sum(1 for indicator in self.character_indicators if indicator in text_lower)
        features['character_mentions'] = char_mentions
        
        # Temporal position features
        for position, indicators in self.temporal_indicators.items():
            count = sum(1 for indicator in indicators if indicator in text_lower)
            features[f'temporal_{position}'] = count
        
        # Named entity features (simplified with fallback)
        try:
            tokens = word_tokenize(text)
            pos_tags = pos_tag(tokens)
            named_entities = ne_chunk(pos_tags)
            
            entity_count = 0
            for chunk in named_entities:
                if hasattr(chunk, 'label'):
                    entity_count += 1
            features['named_entity_count'] = entity_count
        except Exception as e:
            # Fallback: simple capitalized word counting
            words = text.split()
            capitalized_words = [w for w in words if w[0].isupper() and len(w) > 2]
            features['named_entity_count'] = len(capitalized_words)
        
        # Question vs statement (questions less likely to be spoilers)
        features['has_question'] = int('?' in text)
        features['exclamation_count'] = text.count('!')
        
        # Spoiler warning detection
        warning_phrases = ['spoiler', 'don\'t read', 'if you haven\'t', 'warning']
        features['has_spoiler_warning'] = int(any(phrase in text_lower for phrase in warning_phrases))
        
        return features
    
    def train(self, texts: List[str] = None, labels: List[int] = None):
        """Train the ensemble model"""
        if texts is None or labels is None:
            texts, labels = self.create_sample_data()
        
        print("Extracting features...")
        feature_dicts = [self.extract_features(text) for text in texts]
        feature_df = pd.DataFrame(feature_dicts)
        
        # Prepare TF-IDF features
        tfidf_features = self.vectorizer.fit_transform(texts).toarray()
        
        # Combine all features
        combined_features = np.hstack([
            tfidf_features,
            self.scaler.fit_transform(feature_df)
        ])
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            combined_features, labels, test_size=0.2, random_state=42
        )
        
        # Create ensemble model
        models = [
            ('rf', RandomForestClassifier(n_estimators=100, random_state=42)),
            ('lr', LogisticRegression(random_state=42, max_iter=1000)),
            ('svm', SVC(probability=True, random_state=42))
        ]
        
        self.ensemble_model = VotingClassifier(estimators=models, voting='soft')
        
        print("Training ensemble model...")
        self.ensemble_model.fit(X_train, y_train)
        
        # Evaluate
        y_pred = self.ensemble_model.predict(X_test)
        print("\nModel Performance:")
        print(classification_report(y_test, y_pred))
        
        self.is_trained = True
        print("Training completed!")
    
    def detect_spoilers(self, text: str) -> SpoilerResult:
        """Main spoiler detection method"""
        if not self.is_trained:
            print("Model not trained. Training with sample data...")
            self.train()
        
        # Extract features
        features = self.extract_features(text)
        feature_df = pd.DataFrame([features])
        
        # Get TF-IDF features
        tfidf_features = self.vectorizer.transform([text]).toarray()
        
        # Combine features
        scaled_features = self.scaler.transform(feature_df)
        combined_features = np.hstack([tfidf_features, scaled_features])
        
        # Predict
        prediction = self.ensemble_model.predict(combined_features)[0]
        confidence = self.ensemble_model.predict_proba(combined_features)[0][1]
        
        # Determine spoiler type and severity
        spoiler_type = self._determine_spoiler_type(text, features)
        severity_score = self._calculate_severity_score(features)
        detected_entities = self._extract_entities(text)
        temporal_position = self._determine_temporal_position(features)
        explanation = self._generate_explanation(features, spoiler_type)
        
        return SpoilerResult(
            is_spoiler=bool(prediction),
            confidence=float(confidence),
            spoiler_type=spoiler_type,
            severity_score=severity_score,
            detected_entities=detected_entities,
            emotional_intensity=features['emotional_intensity'],
            temporal_position=temporal_position,
            explanation=explanation
        )
    
    def _determine_spoiler_type(self, text: str, features: Dict) -> str:
        """Determine the type of spoiler"""
        if features['has_death_patterns']:
            return "Character Death"
        elif features['has_ending_patterns']:
            return "Ending Reveal"
        elif features['has_twist_patterns']:
            return "Plot Twist"
        elif features['has_relationship_patterns']:
            return "Relationship Spoiler"
        elif features['has_context_patterns']:
            return "General Plot"
        else:
            return "Unknown"
    
    def _calculate_severity_score(self, features: Dict) -> float:
        """Calculate spoiler severity score (0-1)"""
        severity = 0.0
        
        # Death spoilers are severe
        if features['has_death_patterns']:
            severity += 0.4
        
        # Ending spoilers are very severe
        if features['has_ending_patterns']:
            severity += 0.5
        
        # Plot twists are moderately severe
        if features['has_twist_patterns']:
            severity += 0.3
        
        # High emotional intensity increases severity
        severity += features['emotional_intensity'] * 0.2
        
        # Late temporal position increases severity
        if features['temporal_late'] > 0:
            severity += 0.3
        
        return min(severity, 1.0)
    
    def _extract_entities(self, text: str) -> List[str]:
        """Extract named entities from text with fallback"""
        entities = []
        try:
            tokens = word_tokenize(text)
            pos_tags = pos_tag(tokens)
            named_entities = ne_chunk(pos_tags)
            
            for chunk in named_entities:
                if hasattr(chunk, 'label'):
                    entity = ' '.join([token for token, pos in chunk.leaves()])
                    entities.append(entity)
        except Exception as e:
            # Fallback: extract capitalized words as potential entities
            words = text.split()
            entities = [w for w in words if w[0].isupper() and len(w) > 2 and w.isalpha()]
        
        return entities[:5]  # Limit to 5 entities
    
    def _determine_temporal_position(self, features: Dict) -> Optional[str]:
        """Determine temporal position of spoiler"""
        if features['temporal_late'] > 0:
            return "Late in story"
        elif features['temporal_middle'] > 0:
            return "Middle of story"
        elif features['temporal_early'] > 0:
            return "Early in story"
        return None
    
    def _generate_explanation(self, features: Dict, spoiler_type: str) -> str:
        """Generate explanation for spoiler detection"""
        reasons = []
        
        if features['has_spoiler_warning']:
            reasons.append("contains spoiler warning")
        if features['emotional_intensity'] > 0.5:
            reasons.append("high emotional intensity")
        if spoiler_type != "Unknown":
            reasons.append(f"detected {spoiler_type.lower()} patterns")
        if features['named_entity_count'] > 0:
            reasons.append("mentions specific characters/entities")
        
        if reasons:
            return f"Flagged because text {', '.join(reasons)}"
        else:
            return "Flagged by machine learning model"

# Demonstration and Testing
class MovieShieldDemo:
    """Demo class to showcase the Movie Shield system"""
    
    def __init__(self):
        self.detector = MovieShieldDetector()
    
    def run_demo(self):
        """Run a comprehensive demo"""
        print("=" * 60)
        print("MOVIE SHIELD - ADVANCED SPOILER DETECTION SYSTEM")
        print("=" * 60)
        
        # Train the model
        print("\n🔧 Training the model...")
        self.detector.train()
        
        # Test cases
        test_cases = [
            "I can't believe Tony Stark dies in Endgame!",
            "This movie has great cinematography",
            "The twist when she reveals she's the killer",
            "Going to watch this tonight, heard it's good",
            "Spoiler alert: the ending is mind-blowing",
            "The final battle scene was epic",
            "He sacrifices himself to save everyone in the end",
            "The soundtrack is absolutely beautiful",
            "When they finally get together in season 5",
            "Has anyone seen the new Marvel movie?"
        ]
        
        print("\n🔍 Testing spoiler detection...")
        print("-" * 60)
        
        for i, text in enumerate(test_cases, 1):
            result = self.detector.detect_spoilers(text)
            
            status = "🚨 SPOILER" if result.is_spoiler else "✅ SAFE"
            print(f"\nTest {i}: {text}")
            print(f"Result: {status} (Confidence: {result.confidence:.2f})")
            print(f"Type: {result.spoiler_type}")
            print(f"Severity: {result.severity_score:.2f}")
            if result.temporal_position:
                print(f"Timeline: {result.temporal_position}")
            print(f"Explanation: {result.explanation}")
            print("-" * 40)
    
    def interactive_demo(self):
        """Interactive demo for testing custom text"""
        print("\n🎬 Interactive Movie Shield Demo")
        print("Enter text to check for spoilers (type 'quit' to exit):")
        
        while True:
            user_input = input("\n📝 Enter text: ").strip()
            if user_input.lower() == 'quit':
                break
            
            if user_input:
                result = self.detector.detect_spoilers(user_input)
                
                print(f"\n{'🚨 SPOILER DETECTED!' if result.is_spoiler else '✅ No spoilers detected'}")
                print(f"Confidence: {result.confidence:.2f}")
                print(f"Spoiler Type: {result.spoiler_type}")
                print(f"Severity Score: {result.severity_score:.2f}")
                print(f"Emotional Intensity: {result.emotional_intensity:.2f}")
                if result.detected_entities:
                    print(f"Detected Entities: {', '.join(result.detected_entities)}")
                if result.temporal_position:
                    print(f"Timeline Position: {result.temporal_position}")
                print(f"Explanation: {result.explanation}")

if __name__ == "__main__":
    # Run the demo
    demo = MovieShieldDemo()
    demo.run_demo()
    
    # Uncomment for interactive demo
    # demo.interactive_demo()
    
    print("\n" + "=" * 60)
    print("Movie Shield Demo Complete!")
    print("The system can be extended with:")
    print("• Real-time social media integration")
    print("• Browser extension capabilities") 
    print("• Advanced transformer models (BERT/RoBERTa)")
    print("• Community feedback integration")
    print("• Multi-language support")
    print("=" * 60)