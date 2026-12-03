import Aurora from './Aurora';
import FuzzyText from './FuzzyText';

const ServiceDown = () => {
    return (
        <div className='relative bg-black top-0 left-0 w-screen h-screen overflow-hidden'>
            <Aurora
                colorStops={["#00D8FF", "#7CFF67", "#00D8FF"]}
                blend={0.2}
                amplitude={1.0}
                speed={1}
            />
            <div className='absolute flex flex-col items-center gap-y-4 top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2'>
                <div className='mb-10'>
                    <FuzzyText 
                        fontSize={120}
                        fontWeight={700}
                        color="white"
                        fontFamily='inherit'
                        baseIntensity={0.2} 
                        hoverIntensity={0.5} 
                        enableHover={true}
                    >
                        404
                    </FuzzyText>
                </div>
                <FuzzyText 
                    fontSize={30}
                    fontWeight={700}
                    color="white"
                    fontFamily='inherit'
                    baseIntensity={0.2} 
                    hoverIntensity={0.5} 
                    enableHover={true}
                >
                    Looks like the application took a coffee break! ☕
                </FuzzyText>
                <FuzzyText 
                    fontSize={30}
                    fontWeight={700}
                    color="white"
                    fontFamily='inherit'
                    baseIntensity={0.2} 
                    hoverIntensity={0.5} 
                    enableHover={true}
                >
                    Did you forget to start the EXE file?
                </FuzzyText>
                <FuzzyText 
                    fontSize={30}
                    fontWeight={700}
                    color="white"
                    fontFamily='inherit'
                    baseIntensity={0.2} 
                    hoverIntensity={0.5} 
                    enableHover={true}
                >
                    Fire it up and let's roll!
                </FuzzyText>
                <div className="loader mt-10" />
            </div>
        </div>
    )
}

export default ServiceDown;