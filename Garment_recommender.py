"""
GARMENT RECOMMENDATION SYSTEM
By CASS 🪽

Provides smart garment recommendations based on:
- Body measurements
- Body type
- Style preferences
- Fit optimization
"""

class GarmentRecommender:
    """
    Recommends garments based on body measurements and type.
    Uses fashion industry standards for fit and proportions.
    """
    
    def __init__(self):
        # Body type categories
        self.body_types = {
            "athletic": "Balanced proportions, defined shoulders",
            "slim": "Narrower frame, lean build",
            "stocky": "Wider frame, broader shoulders",
            "average": "Balanced proportions"
        }
    
    def classify_body_type(self, measurements):
        """
        Classify body type based on measurements.
        
        Args:
            measurements: Dict with 'shoulder_width', 'chest_width', 'torso_height'
        
        Returns:
            str: Body type classification
        """
        if not measurements:
            return "average"
        
        shoulder = measurements.get('shoulder_width', 18)
        chest = measurements.get('chest_width', 16)
        torso = measurements.get('torso_height', 24)
        
        # Calculate proportions
        shoulder_chest_ratio = shoulder / chest if chest > 0 else 1.0
        
        # Classification logic
        if shoulder_chest_ratio > 1.4:
            return "athletic"  # Broad shoulders relative to chest
        elif shoulder_chest_ratio < 1.2:
            return "stocky"    # Wider chest relative to shoulders
        elif shoulder < 17:
            return "slim"      # Narrower frame
        else:
            return "average"
    
    def recommend_garments(self, measurements, available_garments):
        """
        Recommend best garments for body type.
        
        Args:
            measurements: Dict with body measurements
            available_garments: Dict of {name: GarmentLayer}
        
        Returns:
            Dict with recommendations per layer
        """
        body_type = self.classify_body_type(measurements)
        size = self._recommend_size(measurements)
        
        recommendations = {
            "base": [],
            "mid": [],
            "outer": [],
            "body_type": body_type,
            "size": size
        }
        
        # Analyze each garment
        for name, garment in available_garments.items():
            score = self._score_garment(garment, body_type, measurements)
            fit_type = garment.layer_type
            
            recommendations[fit_type].append({
                "name": name,
                "score": score,
                "reason": self._get_recommendation_reason(garment, body_type, score)
            })
        
        # Sort by score
        for layer in ["base", "mid", "outer"]:
            recommendations[layer].sort(key=lambda x: x["score"], reverse=True)
        
        return recommendations
    
    def _score_garment(self, garment, body_type, measurements):
        """
        Score garment fit for body type (0-100).
        
        Higher score = better fit for body type
        """
        score = 50  # Base score
        
        shoulder = measurements.get('shoulder_width', 18)
        
        # Athletic body type
        if body_type == "athletic":
            if garment.fabric_type in ["cotton", "knit"]:
                score += 15  # Fitted fabrics show definition
            if hasattr(garment, 'fit_style'):
                if garment.name in ["Tank Top", "V-Neck"]:
                    score += 20  # Emphasize shoulders
        
        # Slim body type
        elif body_type == "slim":
            if garment.name in ["Crew Neck Tee", "Long-Sleeve Henley"]:
                score += 15  # Add visual bulk
            if garment.fabric_type == "knit":
                score += 10  # Texture adds dimension
        
        # Stocky body type
        elif body_type == "stocky":
            if garment.name in ["Button-Down", "Polo Shirt"]:
                score += 15  # Structured pieces
            if garment.fabric_type in ["smooth", "denim"]:
                score += 10  # Streamlined look
        
        # Average body type - most things work
        else:
            score += 10  # Baseline bonus
        
        # Penalize poor size matches
        size = self._recommend_size(measurements)
        if size in ["XS", "S"] and garment.name in ["Hoodie"]:
            score -= 10  # Oversized on small frame
        elif size in ["XL", "XXL"] and garment.name in ["Tank Top"]:
            score -= 10  # Too revealing for larger builds
        
        return max(0, min(100, score))  # Clamp to 0-100
    
    def _get_recommendation_reason(self, garment, body_type, score):
        """Get human-readable reason for recommendation"""
        if score >= 80:
            return "Excellent fit for your build"
        elif score >= 65:
            return "Great choice"
        elif score >= 50:
            return "Good option"
        elif score >= 35:
            return "Acceptable fit"
        else:
            return "Consider alternatives"
    
    def _recommend_size(self, measurements):
        """Recommend size based on shoulder width"""
        shoulder = measurements.get('shoulder_width', 18)
        
        if shoulder < 16:
            return "XS"
        elif shoulder < 17.5:
            return "S"
        elif shoulder < 19:
            return "M"
        elif shoulder < 20.5:
            return "L"
        elif shoulder < 22:
            return "XL"
        else:
            return "XXL"
    
    def get_style_tips(self, body_type):
        """
        Get general style tips for body type.
        
        Args:
            body_type: str (athletic, slim, stocky, average)
        
        Returns:
            List of style tips
        """
        tips = {
            "athletic": [
                "Fitted garments emphasize your build",
                "V-necks highlight shoulder width",
                "Avoid overly baggy clothes"
            ],
            "slim": [
                "Layering adds visual bulk",
                "Textured fabrics create dimension",
                "Consider regular or relaxed fits"
            ],
            "stocky": [
                "Structured pieces create lines",
                "Vertical stripes elongate",
                "Avoid tight-fitting garments"
            ],
            "average": [
                "Most styles work well for you",
                "Experiment with different fits",
                "Focus on personal style preferences"
            ]
        }
        
        return tips.get(body_type, tips["average"])
    
    def create_outfit_recommendation(self, body_type, occasion="casual"):
        """
        Recommend complete outfit for occasion.
        
        Args:
            body_type: str
            occasion: str (casual, formal, athletic)
        
        Returns:
            Dict with BASE, MID, OUTER recommendations
        """
        outfits = {
            "casual": {
                "athletic": {
                    "base": "White T-Shirt",
                    "mid": None,
                    "outer": "Denim Jacket"
                },
                "slim": {
                    "base": "Crew Neck Tee",
                    "mid": "Plaid Flannel",
                    "outer": "Hoodie"
                },
                "stocky": {
                    "base": "V-Neck",
                    "mid": "Button-Down",
                    "outer": "Black Jacket"
                },
                "average": {
                    "base": "White T-Shirt",
                    "mid": None,
                    "outer": "Hoodie"
                }
            },
            "formal": {
                "athletic": {
                    "base": "White T-Shirt",
                    "mid": "White Button-Down",
                    "outer": "Black Jacket"
                },
                "slim": {
                    "base": "Crew Neck Tee",
                    "mid": "Blue Button-Down",
                    "outer": "Denim Jacket"
                },
                "stocky": {
                    "base": "V-Neck",
                    "mid": "White Button-Down",
                    "outer": "Black Jacket"
                },
                "average": {
                    "base": "White T-Shirt",
                    "mid": "Blue Button-Down",
                    "outer": "Denim Jacket"
                }
            },
            "athletic": {
                "athletic": {
                    "base": "Tank Top",
                    "mid": None,
                    "outer": "Windbreaker"
                },
                "slim": {
                    "base": "Long-Sleeve",
                    "mid": None,
                    "outer": "Hoodie"
                },
                "stocky": {
                    "base": "Crew Neck Tee",
                    "mid": None,
                    "outer": "Windbreaker"
                },
                "average": {
                    "base": "White T-Shirt",
                    "mid": None,
                    "outer": "Hoodie"
                }
            }
        }
        
        return outfits.get(occasion, outfits["casual"]).get(body_type, outfits["casual"]["average"])


# Example usage
if __name__ == "__main__":
    # Create recommender
    recommender = GarmentRecommender()
    
    # Example measurements
    measurements = {
        'shoulder_width': 21.5,  # XL size
        'chest_width': 15.2,
        'torso_height': 26.0
    }
    
    # Classify body type
    body_type = recommender.classify_body_type(measurements)
    print(f"Body Type: {body_type}")
    print(f"Recommended Size: {recommender._recommend_size(measurements)}")
    
    # Get style tips
    print("\nStyle Tips:")
    for tip in recommender.get_style_tips(body_type):
        print(f"  • {tip}")
    
    # Get outfit recommendation
    print("\nRecommended Casual Outfit:")
    outfit = recommender.create_outfit_recommendation(body_type, "casual")
    print(f"  BASE: {outfit['base']}")
    print(f"  MID: {outfit['mid'] or 'None'}")
    print(f"  OUTER: {outfit['outer']}")